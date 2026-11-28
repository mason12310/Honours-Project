#!/usr/bin/env node
import { spawnSync } from 'node:child_process'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  bucketIssue,
  escapeMarkdown,
  formatInlineCode,
  labelNames,
  loadLaneStates,
  loadRepoOverlay,
  malformedTrackLabels,
  planningTrack,
  resolveDeclaredTracks,
  resolveStartGateConfig,
  validTrackLabels,
} from '../../issue-lane/scripts/workflow-data.mjs'

const PICK_LIMIT = 5
const PRIORITIES = ['priority:P0', 'priority:P1', 'priority:P2', 'priority:P3']
const FILTERS = new Set(['ready', 'blocked', 'in-flight', 'local-wip', 'not-ready'])
const ISO_Z_TIMESTAMP_RE = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{3})?Z$/

function fixtureMode(env) {
  return env.ISSUE_STATUS_FIXTURE === '1'
}

function parseLimit(value) {
  if (!/^[1-9]\d*$/.test(String(value))) {
    throw new Error('issue-status: --limit must be a positive integer')
  }
  return Number(value)
}

function requireValue(argv, index, name) {
  const value = argv[index + 1]
  if (!value || value.startsWith('--')) throw new Error(`issue-status: ${name} requires a value`)
  return value
}

function parseArgs(argv, env = process.env) {
  const out = {
    root: resolve(process.cwd()),
    repo: null,
    limit: parseLimit(env.ISSUE_STATUS_LIMIT || 100),
    filter: null,
    query: '',
    now: null,
    help: false,
  }

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i]
    if (arg === '--root') out.root = resolve(requireValue(argv, i, '--root'))
    else if (arg === '--repo') out.repo = requireValue(argv, i, '--repo')
    else if (arg === '--limit') out.limit = parseLimit(requireValue(argv, i, '--limit'))
    else if (arg === '--filter') out.filter = requireValue(argv, i, '--filter')
    else if (arg === '--query') out.query = requireValue(argv, i, '--query')
    else if (arg === '--now') out.now = parseNow(requireValue(argv, i, '--now'))
    else if (arg === '--help' || arg === '-h') out.help = true
    else throw new Error(`issue-status: unknown argument ${arg}`)

    if (arg !== '--help' && arg !== '-h') i += 1
  }

  if (out.filter && !FILTERS.has(out.filter)) {
    throw new Error('issue-status: --filter must be one of ready, blocked, in-flight, local-wip, not-ready')
  }
  return out
}

function parseNow(value) {
  const text = String(value)
  if (!ISO_Z_TIMESTAMP_RE.test(text)) throw new Error('issue-status: --now must be an ISO timestamp')
  const now = new Date(text)
  if (Number.isNaN(now.valueOf())) throw new Error('issue-status: --now must be an ISO timestamp')
  const expected = text.includes('.') ? text : text.replace('Z', '.000Z')
  if (now.toISOString() !== expected) throw new Error('issue-status: --now must be an ISO timestamp')
  return now
}

function parseJson(text, where) {
  try {
    return JSON.parse(text)
  } catch (error) {
    throw new Error(`issue-status: invalid JSON ${where}: ${error.message}`)
  }
}

function readJsonEnv(env, name) {
  if (!env[name]) return null
  return parseJson(env[name], `in ${name}`)
}

function limitedList(items, limit, sourceName) {
  if (!Array.isArray(items)) {
    throw new Error(`issue-status: ${sourceName} must be a JSON array`)
  }
  return {
    items: items.slice(0, limit),
    truncated: items.length > limit,
  }
}

function run(command, args, options = {}) {
  const result = spawnSync(command, args, { encoding: 'utf8', ...options })
  if (result.error) {
    if (result.error.code === 'ENOENT' && command === 'gh') {
      throw new Error('issue-status: gh CLI not found; install gh and run `gh auth login`')
    }
    throw result.error
  }
  if (result.status !== 0) {
    const stderr = (result.stderr || '').trim()
    const authHint = /auth|login|not logged/i.test(stderr) ? ' (run: gh auth login)' : ''
    throw new Error(`issue-status: ${command} ${args.join(' ')} failed${authHint}${stderr ? `: ${stderr}` : ''}`)
  }
  return result.stdout
}

export function resolveExecutionRoot(root, env = process.env) {
  const resolvedRoot = resolve(root)
  if (fixtureMode(env)) return resolvedRoot

  const result = spawnSync('git', ['-C', resolvedRoot, 'rev-parse', '--show-toplevel'], { encoding: 'utf8' })
  if (result.status !== 0) {
    throw new Error('issue-status: open the target git repository before running issue-status')
  }
  return resolve(result.stdout.trim())
}

function resolveRepo(args, env) {
  if (args.repo) return args.repo
  if (fixtureMode(env)) {
    if (!env.ISSUE_STATUS_REPO) {
      throw new Error('issue-status: ISSUE_STATUS_REPO is required when ISSUE_STATUS_FIXTURE=1')
    }
    return env.ISSUE_STATUS_REPO
  }

  const stdout = run('gh', ['repo', 'view', '--json', 'nameWithOwner'], { cwd: args.root })
  const parsed = parseJson(stdout, 'from gh repo view')
  if (!parsed.nameWithOwner) throw new Error('issue-status: gh repo view did not return nameWithOwner')
  return parsed.nameWithOwner
}

function fetchIssues(repo, limit, env, root) {
  if (fixtureMode(env)) {
    if (!env.ISSUE_STATUS_ISSUES_JSON) {
      throw new Error('issue-status: ISSUE_STATUS_ISSUES_JSON is required when ISSUE_STATUS_FIXTURE=1')
    }
    return limitedList(readJsonEnv(env, 'ISSUE_STATUS_ISSUES_JSON'), limit, 'ISSUE_STATUS_ISSUES_JSON')
  }

  const stdout = run(
    'gh',
    ['issue', 'list', '--repo', repo, '--state', 'open', '--json', 'number,title,labels,updatedAt', '--limit', String(limit + 1)],
    { cwd: root },
  )
  return limitedList(parseJson(stdout, 'from gh issue list'), limit, 'gh issue list output')
}

function fetchPrs(repo, limit, env, root) {
  if (fixtureMode(env)) {
    if (!env.ISSUE_STATUS_PRS_JSON) {
      throw new Error('issue-status: ISSUE_STATUS_PRS_JSON is required when ISSUE_STATUS_FIXTURE=1')
    }
    return limitedList(readJsonEnv(env, 'ISSUE_STATUS_PRS_JSON'), limit, 'ISSUE_STATUS_PRS_JSON')
  }

  const stdout = run(
    'gh',
    ['pr', 'list', '--repo', repo, '--state', 'open', '--json', 'number,title,closingIssuesReferences', '--limit', String(limit + 1)],
    { cwd: root },
  )
  return limitedList(parseJson(stdout, 'from gh pr list'), limit, 'gh pr list output')
}

function issueNumbersFromPr(pr) {
  return new Set(
    (pr.closingIssuesReferences || [])
      .map((ref) => Number(ref?.number))
      .filter(Number.isInteger),
  )
}

function prForIssue(issue, prs) {
  const issueNumber = Number(issue.number)
  return prs.find((pr) => issueNumbersFromPr(pr).has(issueNumber)) || null
}

function priorityRank(issue) {
  const ranks = labelNames(issue)
    .map((label) => label.match(/^priority:P([0-3])$/))
    .filter(Boolean)
    .map((match) => Number(match[1]))
  return ranks.length ? Math.min(...ranks) : 4
}

function timeValue(issue) {
  const value = Date.parse(issue.updatedAt || '')
  return Number.isFinite(value) ? value : 0
}

function sortReady(entries) {
  return [...entries].sort((a, b) => {
    const issueA = a.issue
    const issueB = b.issue
    return priorityRank(issueA) - priorityRank(issueB)
      || timeValue(issueB) - timeValue(issueA)
      || Number(issueA.number) - Number(issueB.number)
  })
}

function classifyIssues({ issues, prs, gates, laneStates }) {
  const localWipByIssue = new Map(laneStates.map((state) => [Number(state.issue), state]))
  const buckets = {
    ready: [],
    blocked: [],
    inFlight: [],
    localWip: [],
    notReady: [],
  }

  for (const issue of issues) {
    const pr = prForIssue(issue, prs)
    if (pr) {
      buckets.inFlight.push({ issue, pr, reason: `open PR #${Number(pr.number)}` })
      continue
    }

    const state = localWipByIssue.get(Number(issue.number))
    if (state) {
      buckets.localWip.push({ issue, state, reason: `local lane state ${formatInlineCode(state.phase)}` })
      continue
    }

    const bucket = bucketIssue(issue, gates)
    if (bucket.bucket === 'blocked') buckets.blocked.push({ issue, reason: bucket.reason })
    else if (bucket.bucket === 'not-ready') buckets.notReady.push({ issue, reason: bucket.reason })
    else buckets.ready.push({ issue, reason: 'lane-ready' })
  }

  return buckets
}

function labelsText(issue) {
  const labels = labelNames(issue)
  if (!labels.length) return 'none'
  return labels.map(formatInlineCode).join(', ')
}

function formatIssueLine(entry) {
  const issue = entry.issue
  const detail = entry.pr
    ? `PR #${Number(entry.pr.number)}`
    : entry.state
      ? `phase ${formatInlineCode(entry.state.phase)}`
      : entry.reason
  return `- **#${Number(issue.number)}** · ${formatInlineCode(issue.title)} — ${detail} · labels: ${labelsText(issue)}`
}

function filterSection(buckets, filter, query) {
  if (query) {
    const q = query.toLowerCase()
    const entries = [
      ...buckets.ready,
      ...buckets.blocked,
      ...buckets.localWip,
      ...buckets.inFlight,
      ...buckets.notReady,
    ].filter((entry) => String(entry.issue.title || '').toLowerCase().includes(q))
    return { title: 'Search results', entries }
  }

  if (filter === 'ready') return { title: 'Lane-ready', entries: buckets.ready }
  if (filter === 'blocked') return { title: 'Blocked', entries: buckets.blocked }
  if (filter === 'in-flight') return { title: 'In flight PR', entries: buckets.inFlight }
  if (filter === 'local-wip') return { title: 'Local WIP', entries: buckets.localWip }
  if (filter === 'not-ready') return { title: 'Not-ready', entries: buckets.notReady }
  return null
}

function appendEntrySection(lines, title, entries) {
  lines.push('', `## ${title}`)
  if (!entries.length) {
    lines.push('None.')
    return
  }
  lines.push(...entries.map(formatIssueLine))
}

function renderQueueSummary(lines, buckets) {
  lines.push('## Queue summary')
  lines.push('| Bucket | Count |')
  lines.push('| --- | ---: |')
  lines.push(`| Lane-ready | ${buckets.ready.length} |`)
  lines.push(`| Not-ready | ${buckets.notReady.length} |`)
  lines.push(`| Blocked | ${buckets.blocked.length} |`)
  lines.push(`| Local WIP | ${buckets.localWip.length} |`)
  lines.push(`| In flight PR | ${buckets.inFlight.length} |`)
}

function renderPrioritySummary(lines, issues, gates) {
  lines.push('', '## Priority summary')
  lines.push('| Priority | Count |')
  lines.push('| --- | ---: |')
  for (const priority of PRIORITIES) {
    const count = issues.filter((issue) => labelNames(issue).includes(priority)).length
    lines.push(`| ${priority} | ${count} |`)
  }
  if (gates.requirePriorityLabel === false) {
    lines.push('', 'Priority labels are optional for this repository.')
  }
}

function incrementTrack(summary, issue, key) {
  const track = planningTrack(issue)
  if (!summary.has(track)) summary.set(track, { ready: 0, notReady: 0, blocked: 0, inFlight: 0, localWip: 0 })
  summary.get(track)[key] += 1
}

function renderTrackSummary(lines, buckets) {
  const summary = new Map()
  for (const entry of buckets.ready) incrementTrack(summary, entry.issue, 'ready')
  for (const entry of buckets.notReady) incrementTrack(summary, entry.issue, 'notReady')
  for (const entry of buckets.blocked) incrementTrack(summary, entry.issue, 'blocked')
  for (const entry of buckets.inFlight) incrementTrack(summary, entry.issue, 'inFlight')
  for (const entry of buckets.localWip) incrementTrack(summary, entry.issue, 'localWip')

  lines.push('', '## Track summary')
  if (!summary.size) {
    lines.push('None.')
    return
  }
  lines.push('| Track | Ready | Not-ready | Blocked | In flight | Local WIP |')
  lines.push('| --- | ---: | ---: | ---: | ---: | ---: |')
  for (const [track, counts] of [...summary.entries()].sort(([a], [b]) => a.localeCompare(b))) {
    lines.push(`| ${escapeMarkdown(track)} | ${counts.ready} | ${counts.notReady} | ${counts.blocked} | ${counts.inFlight} | ${counts.localWip} |`)
  }
}

function tableCell(value) {
  return String(value ?? '').replace(/\|/g, '\\|').replace(/\r?\n/g, ' ')
}

function bucketDetailRows(buckets) {
  const rows = []
  for (const entry of buckets.ready) rows.push({ bucket: 'lane-ready', entry })
  for (const entry of buckets.notReady) rows.push({ bucket: 'not-ready', entry })
  for (const entry of buckets.blocked) rows.push({ bucket: 'blocked', entry })
  for (const entry of buckets.localWip) rows.push({ bucket: 'local-wip', entry })
  for (const entry of buckets.inFlight) rows.push({ bucket: 'in-flight-pr', entry })
  return rows.sort((a, b) => Number(a.entry.issue.number) - Number(b.entry.issue.number))
}

function renderBucketDetails(lines, buckets) {
  lines.push('', '## Bucket details')
  const rows = bucketDetailRows(buckets)
  if (!rows.length) {
    lines.push('None.')
    return
  }
  lines.push('| Issue | Title | Bucket | Reason | Labels | Linked PR | Lane state |')
  lines.push('| ---: | --- | --- | --- | --- | --- | --- |')
  for (const { bucket, entry } of rows) {
    const linkedPr = entry.pr ? `#${Number(entry.pr.number)}` : ''
    const laneState = entry.state ? formatInlineCode(entry.state.phase) : ''
    lines.push(`| #${Number(entry.issue.number)} | ${tableCell(formatInlineCode(entry.issue.title))} | ${bucket} | ${tableCell(entry.reason || '')} | ${tableCell(labelsText(entry.issue))} | ${linkedPr} | ${tableCell(laneState)} |`)
  }
}

function buildWarnings({ issues, buckets, laneWarnings, truncated, declaredTracks, trackOverlayWarning }) {
  const warnings = [...laneWarnings]
  if (truncated.issues) warnings.push('Only the first open issues up to `--limit` were inspected.')
  if (truncated.prs) warnings.push('Only the first open PRs up to `--limit` were inspected.')
  if (trackOverlayWarning) warnings.push(`Track declarations were not usable: ${trackOverlayWarning}`)

  for (const issue of issues) {
    for (const label of malformedTrackLabels(issue)) {
      warnings.push(`Issue #${Number(issue.number)} has malformed track label ${formatInlineCode(label)}.`)
    }
    const tracks = validTrackLabels(issue)
    if (tracks.length > 1) {
      warnings.push(`Issue #${Number(issue.number)} has multiple track labels: ${tracks.map(formatInlineCode).join(', ')}.`)
    }
    if (declaredTracks && tracks.length) {
      for (const track of tracks) {
        if (!declaredTracks.has(track)) {
          warnings.push(`Issue #${Number(issue.number)} uses undeclared track ${formatInlineCode(track)}.`)
        }
      }
    }
  }

  for (const entry of buckets.notReady) {
    warnings.push(`Issue #${Number(entry.issue.number)} is not lane-ready: ${entry.reason}.`)
  }
  for (const entry of buckets.blocked) {
    warnings.push(`Issue #${Number(entry.issue.number)} is blocked: ${entry.reason}.`)
  }

  return [...new Set(warnings)]
}

function renderWarnings(lines, warnings) {
  lines.push('', '## Warnings')
  if (!warnings.length) {
    lines.push('None.')
    return
  }
  lines.push(...warnings.map((warning) => `- ${escapeMarkdown(warning)}`))
}

function renderRecommendedNext(lines, buckets, truncated) {
  lines.push('', '## Recommended next')
  if (truncated.issues || truncated.prs) {
    lines.push('Recommendation skipped: more open issues or PRs exist than `--limit` allows.')
    return
  }

  const picks = sortReady(buckets.ready).slice(0, PICK_LIMIT)
  if (!picks.length) {
    lines.push('None.')
    return
  }
  for (const [index, entry] of picks.entries()) {
    lines.push(`${index + 1}. **#${Number(entry.issue.number)}** · ${formatInlineCode(entry.issue.title)}`)
  }
}

export function renderReport({
  repo,
  issues,
  prs,
  gates,
  laneStates,
  truncated = {},
  now = new Date(),
  filter = null,
  query = '',
  laneWarnings = [],
  declaredTracks = null,
  trackOverlayWarning = '',
}) {
  const buckets = classifyIssues({ issues, prs, gates, laneStates })
  const lines = [
    `# Issue status — ${escapeMarkdown(repo)} — ${now.toISOString().slice(0, 10)}`,
    '',
  ]
  const warnings = buildWarnings({ issues, buckets, laneWarnings, truncated, declaredTracks, trackOverlayWarning })

  renderQueueSummary(lines, buckets)
  renderPrioritySummary(lines, issues, gates)
  renderTrackSummary(lines, buckets)
  renderWarnings(lines, warnings)
  renderRecommendedNext(lines, buckets, truncated)
  renderBucketDetails(lines, buckets)

  const filtered = filterSection(buckets, filter, query)
  if (filtered) {
    appendEntrySection(lines, filtered.title, filtered.entries)
    return `${lines.join('\n')}\n`
  }

  appendEntrySection(lines, 'Lane-ready', buckets.ready)
  appendEntrySection(lines, 'Not-ready', buckets.notReady)
  appendEntrySection(lines, 'Blocked', buckets.blocked)
  appendEntrySection(lines, 'Local WIP', buckets.localWip)
  appendEntrySection(lines, 'In flight PR', buckets.inFlight)

  return `${lines.join('\n')}\n`
}

function usage() {
  return [
    'Usage: node skills/issue-status/scripts/report-status.mjs [--root PATH] [--repo owner/repo] [--limit N] [--filter ready|blocked|in-flight|local-wip|not-ready] [--query TEXT] [--now ISO]',
    '',
    'Environment for tests (requires ISSUE_STATUS_FIXTURE=1):',
    '  ISSUE_STATUS_FIXTURE=1',
    '  ISSUE_STATUS_REPO=owner/repo',
    '  ISSUE_STATUS_ISSUES_JSON=[...]',
    '  ISSUE_STATUS_PRS_JSON=[...]',
    '  ISSUE_STATUS_LIMIT=100',
  ].join('\n')
}

export async function main(argv = process.argv.slice(2), env = process.env) {
  try {
    const args = parseArgs(argv, env)
    if (args.help) {
      process.stdout.write(`${usage()}\n`)
      return 0
    }

    const executionRoot = resolveExecutionRoot(args.root, env)
    const repo = resolveRepo({ ...args, root: executionRoot }, env)
    const issuesResult = fetchIssues(repo, args.limit, env, executionRoot)
    const prsResult = fetchPrs(repo, args.limit, env, executionRoot)
    const { overlay } = loadRepoOverlay(executionRoot)
    const gates = resolveStartGateConfig(overlay)
    const laneWarnings = []
    const laneStates = loadLaneStates(executionRoot, (message) => {
      const warning = `lane state ${message.replace(/^warning:\s*/, '')}`
      laneWarnings.push(warning)
      process.stderr.write(`issue-status: ${message}\n`)
    })
    let declaredTracks = null
    let trackOverlayWarning = ''
    try {
      declaredTracks = resolveDeclaredTracks(overlay)
    } catch (error) {
      trackOverlayWarning = error.message
    }

    process.stdout.write(renderReport({
      repo,
      issues: issuesResult.items,
      prs: prsResult.items,
      gates,
      laneStates,
      truncated: { issues: issuesResult.truncated, prs: prsResult.truncated },
      now: args.now || new Date(),
      filter: args.filter,
      query: args.query,
      laneWarnings,
      declaredTracks,
      trackOverlayWarning,
    }))
    return 0
  } catch (error) {
    console.error(error.message)
    return 1
  }
}

const isMain = process.argv[1] && resolve(process.argv[1]) === resolve(fileURLToPath(import.meta.url))
if (isMain) process.exit(await main())
