#!/usr/bin/env node
import { spawnSync } from 'node:child_process'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  bucketIssue,
  escapeMarkdown,
  formatInlineCode,
  isConfidentTrack,
  labelNames,
  loadLaneStates,
  loadRepoOverlay,
  planningTrack,
  resolveStartGateConfig,
} from '../../issue-lane/scripts/workflow-data.mjs'

const DEFAULT_LIMIT = 100
const MS_PER_DAY = 24 * 60 * 60 * 1000
const ISO_Z_TIMESTAMP_RE = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{3})?Z$/

function fixtureMode(env) {
  return env.ISSUE_STANDUP_FIXTURE === '1'
}

function parseLimit(value) {
  if (!/^[1-9]\d*$/.test(String(value))) {
    throw new Error('issue-standup: --limit must be a positive integer')
  }
  return Number(value)
}

function requireValue(argv, index, name) {
  const value = argv[index + 1]
  if (!value || value.startsWith('--')) throw new Error(`issue-standup: ${name} requires a value`)
  return value
}

function parseIso(value, name) {
  const text = String(value)
  if (!ISO_Z_TIMESTAMP_RE.test(text)) throw new Error(`issue-standup: ${name} must be an ISO timestamp`)
  const date = new Date(value)
  if (Number.isNaN(date.valueOf())) throw new Error(`issue-standup: ${name} must be an ISO timestamp`)
  const normalized = date.toISOString()
  const expected = text.includes('.') ? text : text.replace('Z', '.000Z')
  if (normalized !== expected) throw new Error(`issue-standup: ${name} must be an ISO timestamp`)
  return date
}

function parseDays(value) {
  if (!/^[1-9]\d*$/.test(String(value))) {
    throw new Error('issue-standup: --days must be a positive integer')
  }
  return Number(value)
}

function parseArgs(argv, env = process.env) {
  const out = {
    root: resolve(process.cwd()),
    repo: null,
    since: null,
    days: null,
    now: null,
    limit: parseLimit(env.ISSUE_STANDUP_LIMIT || DEFAULT_LIMIT),
    help: false,
  }

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i]
    if (arg === '--root') {
      out.root = resolve(requireValue(argv, i, '--root'))
      i += 1
    } else if (arg === '--repo') {
      out.repo = requireValue(argv, i, '--repo')
      i += 1
    } else if (arg === '--since') {
      out.since = parseIso(requireValue(argv, i, '--since'), '--since')
      i += 1
    } else if (arg === '--days') {
      out.days = parseDays(requireValue(argv, i, '--days'))
      i += 1
    } else if (arg === '--now') {
      out.now = parseIso(requireValue(argv, i, '--now'), '--now')
      i += 1
    } else if (arg === '--limit') {
      out.limit = parseLimit(requireValue(argv, i, '--limit'))
      i += 1
    } else if (arg === '--help' || arg === '-h') {
      out.help = true
    } else {
      throw new Error(`issue-standup: unknown argument ${arg}`)
    }
  }

  return out
}

function resolveWindow(args) {
  const now = args.now || new Date()
  const since = args.since || new Date(now.valueOf() - (args.days || 1) * MS_PER_DAY)
  if (since.valueOf() > now.valueOf()) {
    throw new Error('issue-standup: --since must not be after --now')
  }
  return { since, now }
}

function parseJson(text, where) {
  try {
    return JSON.parse(text)
  } catch (error) {
    throw new Error(`issue-standup: invalid JSON ${where}: ${error.message}`)
  }
}

function readJsonEnv(env, name) {
  if (!env[name]) return null
  return parseJson(env[name], `in ${name}`)
}

function limitedList(items, limit, sourceName) {
  if (!Array.isArray(items)) {
    throw new Error(`issue-standup: ${sourceName} must be a JSON array`)
  }
  return {
    items: items.slice(0, limit),
    truncated: items.length > limit,
  }
}

function requireFixtureArray(env, name) {
  if (!env[name]) {
    throw new Error(`issue-standup: ${name} is required when ISSUE_STANDUP_FIXTURE=1`)
  }
  return readJsonEnv(env, name)
}

function run(command, args, options = {}) {
  const result = spawnSync(command, args, { encoding: 'utf8', ...options })
  if (result.error) {
    if (result.error.code === 'ENOENT' && command === 'gh') {
      throw new Error('issue-standup: gh CLI not found; install gh and run `gh auth login`')
    }
    throw result.error
  }
  if (result.status !== 0) {
    const stderr = (result.stderr || '').trim()
    const authHint = /auth|login|not logged/i.test(stderr) ? ' (run: gh auth login)' : ''
    throw new Error(`issue-standup: ${command} ${args.join(' ')} failed${authHint}${stderr ? `: ${stderr}` : ''}`)
  }
  return result.stdout
}

export function resolveExecutionRoot(root, env = process.env) {
  const resolvedRoot = resolve(root)
  if (fixtureMode(env)) return resolvedRoot

  const result = spawnSync('git', ['-C', resolvedRoot, 'rev-parse', '--show-toplevel'], { encoding: 'utf8' })
  if (result.status !== 0) {
    throw new Error('issue-standup: open the target git repository before running issue-standup')
  }
  return resolve(result.stdout.trim())
}

function resolveRepo(args, env) {
  if (fixtureMode(env)) {
    if (!env.ISSUE_STANDUP_REPO) {
      throw new Error('issue-standup: ISSUE_STANDUP_REPO is required when ISSUE_STANDUP_FIXTURE=1')
    }
    return args.repo || env.ISSUE_STANDUP_REPO
  }
  if (args.repo) return args.repo

  const stdout = run('gh', ['repo', 'view', '--json', 'nameWithOwner'], { cwd: args.root })
  const parsed = parseJson(stdout, 'from gh repo view')
  if (!parsed.nameWithOwner) throw new Error('issue-standup: gh repo view did not return nameWithOwner')
  return parsed.nameWithOwner
}

function fetchOpenIssues(repo, limit, env, root) {
  if (fixtureMode(env)) {
    return limitedList(requireFixtureArray(env, 'ISSUE_STANDUP_OPEN_ISSUES_JSON'), limit, 'ISSUE_STANDUP_OPEN_ISSUES_JSON')
  }

  const stdout = run(
    'gh',
    ['issue', 'list', '--repo', repo, '--state', 'open', '--json', 'number,title,labels,updatedAt', '--limit', String(limit + 1)],
    { cwd: root },
  )
  return limitedList(parseJson(stdout, 'from gh issue list --state open'), limit, 'gh open issue list output')
}

function searchDate(window) {
  return window.since.toISOString().slice(0, 10)
}

function fetchClosedIssues(repo, limit, env, root, window) {
  if (fixtureMode(env)) {
    return limitedList(requireFixtureArray(env, 'ISSUE_STANDUP_CLOSED_ISSUES_JSON'), limit, 'ISSUE_STANDUP_CLOSED_ISSUES_JSON')
  }

  const stdout = run(
    'gh',
    [
      'issue', 'list',
      '--repo', repo,
      '--state', 'closed',
      '--search', `closed:>=${searchDate(window)}`,
      '--json', 'number,title,labels,closedAt,updatedAt',
      '--limit', String(limit + 1),
    ],
    { cwd: root },
  )
  return limitedList(parseJson(stdout, 'from gh issue list --state closed'), limit, 'gh closed issue list output')
}

function fetchOpenPrs(repo, limit, env, root) {
  if (fixtureMode(env)) {
    return limitedList(requireFixtureArray(env, 'ISSUE_STANDUP_OPEN_PRS_JSON'), limit, 'ISSUE_STANDUP_OPEN_PRS_JSON')
  }

  const stdout = run(
    'gh',
    ['pr', 'list', '--repo', repo, '--state', 'open', '--json', 'number,title,closingIssuesReferences,updatedAt', '--limit', String(limit + 1)],
    { cwd: root },
  )
  return limitedList(parseJson(stdout, 'from gh pr list --state open'), limit, 'gh open PR list output')
}

function fetchMergedPrs(repo, limit, env, root, window) {
  if (fixtureMode(env)) {
    return limitedList(requireFixtureArray(env, 'ISSUE_STANDUP_MERGED_PRS_JSON'), limit, 'ISSUE_STANDUP_MERGED_PRS_JSON')
  }

  const stdout = run(
    'gh',
    [
      'pr', 'list',
      '--repo', repo,
      '--state', 'merged',
      '--search', `merged:>=${searchDate(window)}`,
      '--json', 'number,title,closingIssuesReferences,mergedAt,updatedAt',
      '--limit', String(limit + 1),
    ],
    { cwd: root },
  )
  return limitedList(parseJson(stdout, 'from gh pr list --state merged'), limit, 'gh merged PR list output')
}

function dateValue(value) {
  const time = Date.parse(value || '')
  return Number.isFinite(time) ? time : 0
}

function inWindow(value, window) {
  const time = dateValue(value)
  return time >= window.since.valueOf() && time <= window.now.valueOf()
}

function iso(value) {
  const time = dateValue(value)
  return time ? new Date(time).toISOString() : 'unknown time'
}

function issueNumbersFromPr(pr) {
  return new Set(
    (pr.closingIssuesReferences || [])
      .map((ref) => Number(ref?.number))
      .filter(Number.isInteger),
  )
}

function titleFromIssueOrRef(issue, issueNumber, prs) {
  if (issue?.title) return issue.title
  for (const pr of prs) {
    const ref = (pr.closingIssuesReferences || []).find((item) => Number(item?.number) === issueNumber)
    if (ref?.title) return ref.title
  }
  return `Issue ${issueNumber}`
}

function labelsText(issue) {
  const labels = labelNames(issue || {})
  if (!labels.length) return 'none'
  return labels.map(formatInlineCode).join(', ')
}

function sortByActivityDesc(a, b) {
  return dateValue(b.activityAt) - dateValue(a.activityAt)
    || Number(a.issueNumber || a.pr?.number || 0) - Number(b.issueNumber || b.pr?.number || 0)
}

function classifyStandup({ openIssues, closedIssues, openPrs, mergedPrs, gates, laneStates, window }) {
  const openByNumber = new Map(openIssues.map((issue) => [Number(issue.number), issue]))
  const recentClosed = closedIssues.filter((issue) => inWindow(issue.closedAt, window))
  const recentMerged = mergedPrs.filter((pr) => inWindow(pr.mergedAt, window))

  const completedByIssue = new Map()
  for (const issue of recentClosed) {
    const issueNumber = Number(issue.number)
    completedByIssue.set(issueNumber, {
      issueNumber,
      issue,
      prs: [],
      activityAt: issue.closedAt,
    })
  }

  const unlinked = []
  for (const pr of recentMerged) {
    const issueNumbers = [...issueNumbersFromPr(pr)]
    if (!issueNumbers.length) {
      unlinked.push({ type: 'merged-pr', pr, activityAt: pr.mergedAt })
      continue
    }

    for (const issueNumber of issueNumbers) {
      const entry = completedByIssue.get(issueNumber) || {
        issueNumber,
        issue: null,
        prs: [],
        activityAt: pr.mergedAt,
      }
      entry.prs.push(pr)
      if (dateValue(pr.mergedAt) > dateValue(entry.activityAt)) entry.activityAt = pr.mergedAt
      completedByIssue.set(issueNumber, entry)
    }
  }

  const inProgress = []
  const inProgressIssues = new Set()
  for (const pr of openPrs) {
    for (const issueNumber of issueNumbersFromPr(pr)) {
      const issue = openByNumber.get(issueNumber)
      inProgress.push({
        type: 'open-pr',
        issueNumber,
        issue,
        pr,
        activityAt: pr.updatedAt,
      })
      inProgressIssues.add(issueNumber)
    }
  }

  for (const state of laneStates) {
    const issueNumber = Number(state.issue)
    if (inProgressIssues.has(issueNumber)) continue
    inProgress.push({
      type: 'lane-state',
      issueNumber,
      issue: openByNumber.get(issueNumber) || null,
      state,
      activityAt: openByNumber.get(issueNumber)?.updatedAt || '',
    })
    inProgressIssues.add(issueNumber)
  }

  const inProgressTracks = new Set(
    inProgress
      .map((entry) => entry.issue ? planningTrack(entry.issue) : null)
      .filter((track) => track && isConfidentTrack(track)),
  )
  const newlyReady = []
  const blocked = []
  for (const issue of openIssues) {
    const issueNumber = Number(issue.number)
    const bucket = bucketIssue(issue, gates)
    if (bucket.bucket === 'blocked') {
      blocked.push({ issue, reason: bucket.reason, activityAt: issue.updatedAt })
    } else if (bucket.bucket === 'lane-ready' && !inProgressIssues.has(issueNumber)) {
      const track = planningTrack(issue)
      if (isConfidentTrack(track) && inProgressTracks.has(track)) {
        blocked.push({
          issue,
          reason: `same-track in-flight concern on ${formatInlineCode(`track:${track}`)}`,
          activityAt: issue.updatedAt,
        })
      } else if (inWindow(issue.updatedAt, window)) {
        newlyReady.push({ issue, activityAt: issue.updatedAt })
      }
    }
  }

  return {
    completed: [...completedByIssue.values()].sort(sortByActivityDesc),
    inProgress: inProgress.sort(sortByActivityDesc),
    newlyReady: newlyReady.sort(sortByActivityDesc),
    blocked: blocked.sort(sortByActivityDesc),
    unlinked: unlinked.sort(sortByActivityDesc),
  }
}

function completedLine(entry) {
  const issueTitle = titleFromIssueOrRef(entry.issue, entry.issueNumber, entry.prs)
  const parts = []
  if (entry.issue) parts.push(`closed ${iso(entry.issue.closedAt)}`)
  for (const pr of entry.prs.sort((a, b) => Number(a.number) - Number(b.number))) {
    parts.push(`merged PR #${Number(pr.number)} ${iso(pr.mergedAt)}`)
  }
  return `- **#${entry.issueNumber}** · ${formatInlineCode(issueTitle)} — ${parts.join('; ')}`
}

function inProgressLine(entry) {
  if (entry.type === 'lane-state') {
    return `- **#${entry.issueNumber}** · local lane state ${formatInlineCode(entry.state.phase)}`
  }

  const title = entry.issue?.title || `Issue ${entry.issueNumber}`
  return `- **#${entry.issueNumber}** · ${formatInlineCode(title)} — open PR #${Number(entry.pr.number)} · labels: ${labelsText(entry.issue)}`
}

function readyLine(entry) {
  return `- **#${Number(entry.issue.number)}** · ${formatInlineCode(entry.issue.title)} — updated ${iso(entry.issue.updatedAt)} · labels: ${labelsText(entry.issue)}`
}

function blockedLine(entry) {
  return `- **#${Number(entry.issue.number)}** · ${formatInlineCode(entry.issue.title)} — ${entry.reason} · labels: ${labelsText(entry.issue)}`
}

function unlinkedLine(entry) {
  if (entry.type === 'merged-pr') {
    return `- PR #${Number(entry.pr.number)} · ${formatInlineCode(entry.pr.title)} — merged ${iso(entry.pr.mergedAt)}`
  }
  return '- Unknown activity.'
}

function appendSection(lines, heading, entries, formatter) {
  lines.push('', `## ${heading}`)
  if (!entries.length) {
    lines.push('None.')
    return
  }
  lines.push(...entries.map(formatter))
}

function suggestedNextAction(buckets, truncated) {
  if (Object.values(truncated).some(Boolean)) {
    return 'Rerun with a higher `--limit` before using this standup as complete.'
  }
  if (buckets.blocked.length) {
    const issue = buckets.blocked[0].issue
    return `Review blocked or same-track concern on issue #${Number(issue.number)} before starting more lane work.`
  }
  if (buckets.newlyReady.length) {
    const issue = buckets.newlyReady[0].issue
    return `Start the next lane from #${Number(issue.number)}.`
  }
  if (buckets.inProgress.length) {
    return 'Follow up on the in-progress PRs or local lane states before picking new work.'
  }
  return 'No immediate issue-lane action found in this window.'
}

export function renderReport({
  repo,
  openIssues,
  closedIssues,
  openPrs,
  mergedPrs,
  gates,
  laneStates,
  window,
  truncated = {},
}) {
  const buckets = classifyStandup({ openIssues, closedIssues, openPrs, mergedPrs, gates, laneStates, window })
  const lines = [
    `# Issue standup — ${escapeMarkdown(repo)} — ${window.now.toISOString().slice(0, 10)}`,
    '',
    '## Window',
    `${window.since.toISOString()} → ${window.now.toISOString()}`,
  ]

  appendSection(lines, 'Completed or merged', buckets.completed, completedLine)
  appendSection(lines, 'In progress', buckets.inProgress, inProgressLine)
  appendSection(lines, 'Newly ready', buckets.newlyReady, readyLine)
  appendSection(lines, 'Blocked or needs human', buckets.blocked, blockedLine)
  appendSection(lines, 'Unlinked recent activity', buckets.unlinked, unlinkedLine)

  lines.push('', '## Suggested next action', suggestedNextAction(buckets, truncated))
  return `${lines.join('\n')}\n`
}

function usage() {
  return [
    'Usage: node skills/issue-standup/scripts/report-standup.mjs [--root PATH] [--repo owner/repo] [--since ISO] [--days N] [--now ISO] [--limit N]',
    '',
    'Environment for tests (requires ISSUE_STANDUP_FIXTURE=1):',
    '  ISSUE_STANDUP_FIXTURE=1',
    '  ISSUE_STANDUP_REPO=owner/repo',
    '  ISSUE_STANDUP_OPEN_ISSUES_JSON=[...]',
    '  ISSUE_STANDUP_CLOSED_ISSUES_JSON=[...]',
    '  ISSUE_STANDUP_OPEN_PRS_JSON=[...]',
    '  ISSUE_STANDUP_MERGED_PRS_JSON=[...]',
    '  ISSUE_STANDUP_LIMIT=100',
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
    const window = resolveWindow(args)
    const openIssuesResult = fetchOpenIssues(repo, args.limit, env, executionRoot)
    const closedIssuesResult = fetchClosedIssues(repo, args.limit, env, executionRoot, window)
    const openPrsResult = fetchOpenPrs(repo, args.limit, env, executionRoot)
    const mergedPrsResult = fetchMergedPrs(repo, args.limit, env, executionRoot, window)
    const { overlay } = loadRepoOverlay(executionRoot)
    const gates = resolveStartGateConfig(overlay)
    const laneStates = loadLaneStates(executionRoot, (message) => process.stderr.write(`issue-standup: ${message}\n`))

    process.stdout.write(renderReport({
      repo,
      openIssues: openIssuesResult.items,
      closedIssues: closedIssuesResult.items,
      openPrs: openPrsResult.items,
      mergedPrs: mergedPrsResult.items,
      gates,
      laneStates,
      window,
      truncated: {
        openIssues: openIssuesResult.truncated,
        closedIssues: closedIssuesResult.truncated,
        openPrs: openPrsResult.truncated,
        mergedPrs: mergedPrsResult.truncated,
      },
    }))
    return 0
  } catch (error) {
    console.error(error.message)
    return 1
  }
}

const isMain = process.argv[1] && resolve(process.argv[1]) === resolve(fileURLToPath(import.meta.url))
if (isMain) process.exit(await main())
