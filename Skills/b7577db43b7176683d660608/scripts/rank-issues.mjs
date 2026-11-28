#!/usr/bin/env node
import { existsSync, readFileSync, lstatSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { loadLaneStates as loadSharedLaneStates } from '../../issue-lane/scripts/workflow-data.mjs'

const DEFAULT_REQUIRE_LABELS = ['status:ready']
const DEFAULT_BLOCK_LABELS = ['agent:needs-human', 'status:merged-dev']
const PRIORITY_LABEL = /^priority:P([0-3])$/
const TRACK_NAME_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/
const MAX_REPO_FILE_BYTES = 64 * 1024
const UNCLASSIFIED_TRACK = 'unclassified'
const STAGE_BATCH_DOCS = 'batch — docs-only, single PR preferred'
const STAGE_PARALLEL_HINT = 'parallel hint — different tracks'
const STAGE_SEQUENCE_HINT = 'sequence hint — same track'
const STAGE_SINGLE_ISSUE = 'single issue'
const STAGE_WAIT_HINT = 'wait hint — same track in flight'
const PICK_LIMIT = 5

function fixtureMode(env) {
  return env.ISSUE_NEXT_FIXTURE === '1'
}

function unionLabels(...lists) {
  return [...new Set(lists.flat().map(String))]
}

function sanitizeUntrustedText(value) {
  return String(value ?? '')
    .replace(/\u001b\][^\u0007]*(?:\u0007|\u001b\\)/g, '')
    .replace(/\u001b\[[0-?]*[ -/]*[@-~]/g, '')
    .replace(/[\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069\ufeff]/g, '')
    .replace(/\s+/g, ' ')
    .trim()
}

function cleanTitle(value) {
  return sanitizeUntrustedText(value)
}

function validStringArray(value) {
  return Array.isArray(value) && value.every((item) => typeof item === 'string' && item.trim())
}

function escapeMarkdown(value) {
  return cleanTitle(value)
    .replace(/\\/g, '\\\\')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/([`*_{}\[\]()#+.!|])/g, '\\$1')
}

function formatInlineCode(value) {
  const text = cleanTitle(value)
  const runs = text.match(/`+/g) || []
  const delimiter = '`'.repeat(Math.max(1, ...runs.map((run) => run.length + 1)))
  const padding = text.startsWith('`') || text.endsWith('`') ? ' ' : ''
  return `${delimiter}${padding}${text}${padding}${delimiter}`
}

export function labelNames(issue) {
  return (issue.labels || [])
    .map((label) => (typeof label === 'string' ? label : label?.name))
    .filter(Boolean)
    .map(String)
}

export function resolveStartGates(overlay = {}, overlayPath = '.issue-lane/repo.json') {
  const gates = overlay.startGates ?? {}
  if (typeof gates !== 'object' || Array.isArray(gates)) {
    throw new Error(`issue-next: ${overlayPath} startGates must be an object`)
  }
  if (gates.requireLabels != null && (!validStringArray(gates.requireLabels) || gates.requireLabels.length === 0)) {
    throw new Error(`issue-next: ${overlayPath} startGates.requireLabels must be a non-empty array of non-empty strings`)
  }
  if (gates.blockLabels != null && !validStringArray(gates.blockLabels)) {
    throw new Error(`issue-next: ${overlayPath} startGates.blockLabels must be an array of non-empty strings`)
  }
  if (gates.requirePriorityLabel != null && typeof gates.requirePriorityLabel !== 'boolean') {
    throw new Error(`issue-next: ${overlayPath} startGates.requirePriorityLabel must be a boolean`)
  }
  const requireLabels = Array.isArray(gates.requireLabels)
    ? gates.requireLabels.map(String)
    : DEFAULT_REQUIRE_LABELS
  const blockLabels = unionLabels(
    DEFAULT_BLOCK_LABELS,
    Array.isArray(gates.blockLabels) ? gates.blockLabels.map(String) : DEFAULT_BLOCK_LABELS,
  )
  const requirePriorityLabel = gates.requirePriorityLabel === false ? false : true
  return { requireLabels, blockLabels, requirePriorityLabel }
}

export function resolveDeclaredTracks(overlay = {}, overlayPath = '.issue-lane/repo.json') {
  const tracks = overlay.tracks
  if (tracks === undefined) return null // not declared → no validation
  if (!Array.isArray(tracks)) {
    throw new Error(`issue-next: ${overlayPath} tracks must be an array`)
  }
  const names = []
  for (const entry of tracks) {
    const name = typeof entry === 'string' ? entry : entry && entry.name
    if (typeof name !== 'string' || !name.trim()) {
      throw new Error(`issue-next: ${overlayPath} each track needs a non-empty name`)
    }
    names.push(name.trim())
  }
  return new Set(names)
}

function readRepoFile(path) {
  const stat = lstatSync(path)
  if (!stat.isFile()) {
    throw new Error(`issue-next: refusing non-regular file ${path}`)
  }
  if (stat.size > MAX_REPO_FILE_BYTES) {
    throw new Error(`issue-next: refusing oversized file ${path} (${stat.size} bytes)`)
  }
  return readFileSync(path, 'utf8')
}

export function bucketIssue(issue, gates) {
  const names = labelNames(issue)
  const blocked = gates.blockLabels.find((label) => names.includes(label))
  if (blocked) return { bucket: 'blocked', reason: `blocked label ${formatInlineCode(blocked)}` }

  const missing = gates.requireLabels.find((label) => !names.includes(label))
  if (missing) return { bucket: 'not-ready', reason: `missing label ${formatInlineCode(missing)}` }

  if (gates.requirePriorityLabel !== false) {
    const priorityLabels = names.filter((name) => PRIORITY_LABEL.test(name))
    if (priorityLabels.length !== 1) {
      return { bucket: 'not-ready', reason: `expected exactly one priority label; found ${priorityLabels.length}` }
    }
  }

  return { bucket: 'lane-ready', reason: 'lane-ready' }
}

export function priorityRank(issue) {
  const ranks = labelNames(issue)
    .map((label) => label.match(PRIORITY_LABEL))
    .filter(Boolean)
    .map((match) => Number(match[1]))
  return ranks.length ? Math.min(...ranks) : 4
}

function priorityText(issue) {
  const ranked = labelNames(issue)
    .map((label) => {
      const match = label.match(PRIORITY_LABEL)
      return match ? { label, rank: Number(match[1]) } : null
    })
    .filter(Boolean)
  if (!ranked.length) return 'no priority'
  ranked.sort((a, b) => a.rank - b.rank)
  return ranked[0].label
}

function timeValue(issue) {
  const value = Date.parse(issue.updatedAt || '')
  return Number.isFinite(value) ? value : 0
}

export function sortReady(issues) {
  return [...issues].sort((a, b) => {
    const byPriority = priorityRank(a) - priorityRank(b)
    if (byPriority !== 0) return byPriority

    const byUpdated = timeValue(b) - timeValue(a)
    if (byUpdated !== 0) return byUpdated

    return Number(a.number) - Number(b.number)
  })
}

const TRACK_LABEL = /^track:(.+)$/

// Track comes from an explicit `track:<name>` label (first one wins).
// Issues without one are unclassified — ranked by priority, no parallel hints.
export function planningTrack(issue) {
  for (const name of labelNames(issue)) {
    const match = name.match(TRACK_LABEL)
    const track = match ? sanitizeUntrustedText(match[1]) : ''
    if (TRACK_NAME_RE.test(track)) return track
  }
  return UNCLASSIFIED_TRACK
}

export function isPlanningDocsOnly(issue) {
  const title = sanitizeUntrustedText(issue.title)
  const labels = labelNames(issue).map(sanitizeUntrustedText)
  return /\bdocs?-only\b/i.test(title)
    || labels.some((label) => /^(?:docs?-only|type:docs?-only|scope:docs?-only)$/i.test(label))
}

function analyzePlanIssue(issue) {
  return {
    issue,
    number: Number(issue.number),
    track: planningTrack(issue),
    docsOnly: isPlanningDocsOnly(issue),
  }
}

function isConfidentTrack(track) {
  return track !== UNCLASSIFIED_TRACK
}

function inFlightPlanningTracks(inFlight) {
  return new Set(
    inFlight
      .map(({ issue }) => planningTrack(issue))
      .filter(isConfidentTrack),
  )
}

function hintTags(analysis, allAnalyses, inFlightTracks, pairCandidates = []) {
  const tags = [`track:${analysis.track}`]

  if (isConfidentTrack(analysis.track) && inFlightTracks.has(analysis.track)) tags.push('blocked-by:in-flight')

  const conflicts = allAnalyses
    .filter((other) => other.number !== analysis.number && other.track === analysis.track && isConfidentTrack(analysis.track))
    .map((other) => other.number)
    .sort((a, b) => a - b)

  for (const number of conflicts) tags.push(`conflicts-with:#${number}`)

  if (isConfidentTrack(analysis.track) && !inFlightTracks.has(analysis.track)) {
    const pairs = pairCandidates
      .filter((other) => other.number !== analysis.number && other.track !== analysis.track && !inFlightTracks.has(other.track))
      .filter((other) => isConfidentTrack(other.track))
      .map((other) => other.number)
      .sort((a, b) => a - b)

    for (const number of pairs) tags.push(`pairs-with:#${number}`)
  }

  return tags
}

function formatTags(tags) {
  return tags.map((tag) => tag.startsWith('track:') ? `track:${escapeMarkdown(tag.slice('track:'.length))}` : tag).join(', ')
}

function priorityGroups(analyses) {
  const groups = new Map()
  for (const analysis of analyses) {
    const rank = priorityRank(analysis.issue)
    if (!groups.has(rank)) groups.set(rank, [])
    groups.get(rank).push(analysis)
  }
  return [...groups.entries()]
    .sort(([a], [b]) => a - b)
    .map(([, group]) => group)
}

function groupedByTrack(analyses) {
  const groups = new Map()
  for (const analysis of analyses) {
    if (!groups.has(analysis.track)) groups.set(analysis.track, [])
    groups.get(analysis.track).push(analysis)
  }
  return groups
}

function stageKind(entries, hasConflict) {
  if (entries.length > 1 && entries.every((entry) => entry.docsOnly)) {
    return STAGE_BATCH_DOCS
  }
  if (entries.length > 1 && !hasConflict) return STAGE_PARALLEL_HINT
  if (hasConflict) return STAGE_SEQUENCE_HINT
  return STAGE_SINGLE_ISSUE
}

function appendConfidentRunnableStages(stages, confidentSlice) {
  if (!confidentSlice.length) return

  const byTrack = groupedByTrack(confidentSlice)
  const trackGroups = [...byTrack.values()]
  const hasConflict = trackGroups.some((trackGroup) => trackGroup.length > 1)

  if (hasConflict && trackGroups.length === 1) {
    stages.push({ kind: STAGE_SEQUENCE_HINT, entries: confidentSlice })
    return
  }

  const heads = trackGroups.map((trackGroup) => trackGroup[0])
  stages.push({
    kind: stageKind(heads, false),
    entries: heads,
  })

  for (const trackGroup of trackGroups) {
    if (trackGroup.length > 1) {
      stages.push({ kind: STAGE_SEQUENCE_HINT, entries: trackGroup.slice(1), predecessor: trackGroup[0] })
    }
  }
}

export function buildPlanStages(picks, inFlight) {
  const analyses = sortReady(picks).map(analyzePlanIssue)
  const inFlightTracks = inFlightPlanningTracks(inFlight)
  const allStages = []

  for (const group of priorityGroups(analyses)) {
    let index = 0
    while (index < group.length) {
      const current = group[index]

      if (isConfidentTrack(current.track) && inFlightTracks.has(current.track)) {
        allStages.push({ kind: STAGE_WAIT_HINT, entries: [current] })
        index++
        continue
      }

      if (!isConfidentTrack(current.track)) {
        allStages.push({ kind: STAGE_SINGLE_ISSUE, entries: [current] })
        index++
        continue
      }

      let end = index + 1
      while (end < group.length) {
        const next = group[end]
        if (!isConfidentTrack(next.track)) break
        if (inFlightTracks.has(next.track)) break
        end++
      }
      appendConfidentRunnableStages(allStages, group.slice(index, end))
      index = end
    }
  }

  return allStages
}

function formatPlanEntry(entry, stage, tags, index) {
  const issueNumber = `#${entry.number}`
  const tagText = `[${formatTags(tags)}]`

  if (stage.kind === STAGE_WAIT_HINT) {
    return `- **${issueNumber}** ${tagText} — possible in-flight overlap on Track ${escapeMarkdown(entry.track)}`
  }

  if (stage.kind === STAGE_SEQUENCE_HINT) {
    if (stage.predecessor) {
      const predecessor = index === 0 ? stage.predecessor : stage.entries[index - 1]
      return `- **${issueNumber}** ${tagText} — after #${predecessor.number} on Track ${escapeMarkdown(entry.track)}`
    }
    if (index === 0) return `- **${issueNumber}** ${tagText} — first on Track ${escapeMarkdown(entry.track)}`
    return `- **${issueNumber}** ${tagText} — after #${stage.entries[index - 1].number} on Track ${escapeMarkdown(entry.track)}`
  }

  return `- **${issueNumber}** ${tagText} — Track ${escapeMarkdown(entry.track)}`
}

export function formatPlanSection(picks, inFlight) {
  if (picks.length === 0) return ['## Plan', 'None.']

  const analyses = sortReady(picks).map(analyzePlanIssue)
  const inFlightTracks = inFlightPlanningTracks(inFlight)
  const stages = buildPlanStages(picks, inFlight)
  const lines = ['## Plan']

  stages.forEach((stage, stageIndex) => {
    lines.push('', `### Stage ${stageIndex + 1} (${stage.kind})`)
    const pairCandidates = stage.kind === STAGE_PARALLEL_HINT ? stage.entries : []
    stage.entries.forEach((entry, entryIndex) => {
      lines.push(formatPlanEntry(entry, stage, hintTags(entry, analyses, inFlightTracks, pairCandidates), entryIndex))
    })
  })

  return lines
}

export function formatParallelHintsSection(picks, inFlight) {
  if (picks.length === 0) return ['## Parallel hints', 'None.']

  const analyses = sortReady(picks).map(analyzePlanIssue)
  const inFlightTracks = inFlightPlanningTracks(inFlight)
  const pairCandidatesByNumber = new Map(analyses.map((analysis) => [analysis.number, []]))

  for (const stage of buildPlanStages(picks, inFlight)) {
    if (stage.kind !== STAGE_PARALLEL_HINT) continue
    for (const entry of stage.entries) {
      pairCandidatesByNumber.set(entry.number, stage.entries)
    }
  }

  return [
    '## Parallel hints',
    ...analyses.map((analysis) => `- **#${analysis.number}**: ${formatTags(hintTags(
      analysis,
      analyses,
      inFlightTracks,
      pairCandidatesByNumber.get(analysis.number) || [],
    ))}`),
  ]
}

export function issueNumbersFromPr(pr) {
  const numbers = new Set()
  for (const ref of pr.closingIssuesReferences || []) {
    const number = Number(ref?.number)
    if (Number.isInteger(number)) numbers.add(number)
  }
  return numbers
}

export function issueNumbersFromMergedDevPrBody(pr) {
  const numbers = new Set()
  if (!isMergedDevPr(pr)) return numbers

  const body = String(pr?.body || '')
  const closePattern = /(?:^|[^\w/-])(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*#([1-9]\d*)\b/gi
  let match
  while ((match = closePattern.exec(body)) !== null) {
    const number = Number(match[1])
    if (Number.isInteger(number)) numbers.add(number)
  }
  return numbers
}

export function isMergedDevPr(pr) {
  if (pr?.baseRefName !== 'dev') return false
  const mergedAt = Date.parse(pr?.mergedAt || '')
  return Number.isFinite(mergedAt)
}

export function prBlocksPick(issue, prs) {
  const issueNumber = Number(issue.number)
  return prs.find((pr) => issueNumbersFromPr(pr).has(issueNumber)) || null
}

export function mergedDevPrBlocksPick(issue, mergedDevPrs) {
  const issueNumber = Number(issue.number)
  return mergedDevPrs.find((pr) => issueNumbersFromMergedDevPrBody(pr).has(issueNumber)) || null
}

function parseArgs(argv) {
  const out = { root: process.cwd(), repo: null, limit: Number(process.env.ISSUE_NEXT_LIMIT || 100) }
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i]
    if (arg === '--root') out.root = resolve(argv[++i])
    else if (arg === '--repo') out.repo = argv[++i]
    else if (arg === '--limit') out.limit = Number(argv[++i])
    else if (arg === '--help' || arg === '-h') out.help = true
    else throw new Error(`issue-next: unknown argument ${arg}`)
  }
  if (!Number.isInteger(out.limit) || out.limit < 1) {
    throw new Error('issue-next: --limit must be a positive integer')
  }
  return out
}

function parseJson(text, where) {
  try {
    return JSON.parse(text)
  } catch (error) {
    throw new Error(`issue-next: invalid JSON ${where}: ${error.message}`)
  }
}

function readJsonEnv(env, name) {
  if (!env[name]) return null
  return parseJson(env[name], `in ${name}`)
}

function limitedList(items, limit, sourceName) {
  if (!Array.isArray(items)) {
    throw new Error(`issue-next: ${sourceName} must be a JSON array`)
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
      throw new Error('issue-next: gh CLI not found; install gh and run `gh auth login`')
    }
    throw result.error
  }
  if (result.status !== 0) {
    const stderr = (result.stderr || '').trim()
    const authHint = /auth|login|not logged/i.test(stderr) ? ' (run: gh auth login)' : ''
    throw new Error(`issue-next: ${command} ${args.join(' ')} failed${authHint}${stderr ? `: ${stderr}` : ''}`)
  }
  return result.stdout
}

function resolveGitRoot(root, env) {
  if (fixtureMode(env)) return resolve(root)
  const result = spawnSync('git', ['-C', root, 'rev-parse', '--show-toplevel'], { encoding: 'utf8' })
  if (result.status !== 0) {
    throw new Error('issue-next: open the target git repository in Cursor before running issue-next')
  }
  return resolve(result.stdout.trim())
}

function resolveRepo(args, env) {
  if (args.repo) return args.repo
  if (fixtureMode(env) && env.ISSUE_NEXT_REPO) return env.ISSUE_NEXT_REPO

  const stdout = run('gh', ['repo', 'view', '--json', 'nameWithOwner'], { cwd: args.root })
  const parsed = parseJson(stdout, 'from gh repo view')
  if (!parsed.nameWithOwner) throw new Error('issue-next: gh repo view did not return nameWithOwner')
  return parsed.nameWithOwner
}

function fetchIssues(repo, limit, env, root) {
  if (fixtureMode(env)) {
    if (!env.ISSUE_NEXT_ISSUES_JSON) {
      throw new Error('issue-next: ISSUE_NEXT_ISSUES_JSON is required when ISSUE_NEXT_FIXTURE=1')
    }
    return limitedList(readJsonEnv(env, 'ISSUE_NEXT_ISSUES_JSON'), limit, 'ISSUE_NEXT_ISSUES_JSON')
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
    if (!env.ISSUE_NEXT_PRS_JSON) {
      throw new Error('issue-next: ISSUE_NEXT_PRS_JSON is required when ISSUE_NEXT_FIXTURE=1')
    }
    return limitedList(readJsonEnv(env, 'ISSUE_NEXT_PRS_JSON'), limit, 'ISSUE_NEXT_PRS_JSON')
  }
  const stdout = run(
    'gh',
    ['pr', 'list', '--repo', repo, '--state', 'open', '--json', 'number,title,closingIssuesReferences', '--limit', String(limit + 1)],
    { cwd: root },
  )
  return limitedList(parseJson(stdout, 'from gh pr list'), limit, 'gh pr list output')
}

function fetchMergedDevPrs(repo, limit, env, root) {
  const fixture = fixtureMode(env) ? readJsonEnv(env, 'ISSUE_NEXT_MERGED_DEV_PRS_JSON') : null
  if (fixtureMode(env)) return limitedList(fixture || [], limit, 'ISSUE_NEXT_MERGED_DEV_PRS_JSON')
  const stdout = run(
    'gh',
    ['pr', 'list', '--repo', repo, '--state', 'merged', '--base', 'dev', '--json', 'number,title,body,baseRefName,mergedAt', '--limit', String(limit + 1)],
    { cwd: root },
  )
  return limitedList(parseJson(stdout, 'from gh pr list --state merged --base dev'), limit, 'gh merged dev pr list output')
}

function loadOverlay(root) {
  const overlayPath = join(root, '.issue-lane', 'repo.json')
  if (!existsSync(overlayPath)) return { overlay: {}, overlayPath }
  return { overlay: parseJson(readRepoFile(overlayPath), `at ${overlayPath}`), overlayPath }
}

function loadLaneStates(root) {
  return loadSharedLaneStates(root, (message) => {
    console.error(`issue-next: ${message}`)
  })
}

function formatPickLine(issue, index) {
  return `${index + 1}. **#${Number(issue.number)}** ${escapeMarkdown(priorityText(issue))} · ${escapeMarkdown(issue.title)} — lane-ready`
}

function formatCounts(counts) {
  return [
    '| Bucket | Count |',
    '|--------|------:|',
    `| Lane-ready (eligible for Pick) | ${counts.eligible} |`,
    `| In flight (PR) | ${counts.inFlight} |`,
    `| Merged on dev (stale issue state) | ${counts.mergedDevStale} |`,
    `| Local WIP | ${counts.localWip} |`,
    `| Not lane-ready | ${counts.notReady} |`,
    `| Blocked | ${counts.blocked} |`,
    `| **Open issues inspected** | ${counts.openIssuesInspected} |`,
  ].join('\n')
}

export function formatReport({ repo, issues, prs, mergedDevPrs = [], gates, laneStates, limit = 100, truncated = {}, now = new Date() }) {
  const localWipByIssue = new Map(laneStates.map((state) => [state.issue, state]))
  const eligible = []
  const inFlight = []
  const mergedDevStale = []
  const notReady = []
  const blocked = []

  for (const issue of issues) {
    const pr = prBlocksPick(issue, prs)
    if (pr) {
      inFlight.push({ issue, pr })
      continue
    }

    const bucket = bucketIssue(issue, gates)
    if (bucket.bucket === 'blocked') blocked.push({ issue, reason: bucket.reason })
    else if (bucket.bucket === 'not-ready') notReady.push({ issue, reason: bucket.reason })
    else if (localWipByIssue.has(Number(issue.number))) continue
    else {
      const mergedDevPr = mergedDevPrBlocksPick(issue, mergedDevPrs)
      if (mergedDevPr) mergedDevStale.push({ issue, pr: mergedDevPr })
      else eligible.push(issue)
    }
  }

  const picks = sortReady(eligible).slice(0, PICK_LIMIT)
  const localWipLines = laneStates.map((state) => {
    return `- **#${state.issue}** · phase: ${escapeMarkdown(state.phase)} — lane state at ${formatInlineCode(state.file)}`
  })

  const lines = [
    `# Issue next — ${escapeMarkdown(repo)} — ${now.toISOString().slice(0, 10)}`,
    '',
    '## Pick (lane-ready, no open PR)',
  ]

  const rankingTruncated = Boolean(truncated.issues || truncated.prs || truncated.mergedDevPrs)
  const rankedPicks = rankingTruncated ? [] : picks
  if (issues.length === 0) lines.push('No open issues found.')
  else if (rankingTruncated) {
    lines.push(
      'Ranking skipped: more open issues, open PRs, or merged dev PRs exist than `--limit` allows. Increase `--limit` before using Pick recommendations.',
    )
  } else if (picks.length === 0) lines.push('No lane-ready issues without open PR or active local lane.')
  else lines.push(...picks.map(formatPickLine))

  lines.push(
    '',
    ...formatPlanSection(rankedPicks, inFlight),
    '',
    ...formatParallelHintsSection(rankedPicks, inFlight),
  )

  lines.push(
    '',
    '## In flight (open PR on issue)',
    ...(inFlight.length
      ? inFlight.map(({ issue, pr }) => `- **#${Number(issue.number)}** · ${escapeMarkdown(issue.title)} — PR #${Number(pr.number)} open (${escapeMarkdown(pr.title)})`)
      : ['None.']),
    '',
    '## Merged on dev (stale issue state)',
    ...(mergedDevStale.length
      ? mergedDevStale.map(({ issue, pr }) => `- **#${Number(issue.number)}** · ${escapeMarkdown(issue.title)} — merged dev PR #${Number(pr.number)} references this issue (${escapeMarkdown(pr.title)})`)
      : ['None.']),
    '',
    '## Local WIP',
    ...(localWipLines.length ? localWipLines : ['None.']),
    '',
    '## Not lane-ready',
    ...[...blocked, ...notReady].map(({ issue, reason }) => `- **#${Number(issue.number)}** · ${escapeMarkdown(issue.title)} — ${reason}`),
  )

  if (blocked.length + notReady.length === 0) lines.push('None.')

  lines.push(
    '',
    '## Counts',
    formatCounts({
      eligible: eligible.length,
      inFlight: inFlight.length,
      mergedDevStale: mergedDevStale.length,
      localWip: laneStates.length,
      notReady: notReady.length,
      blocked: blocked.length,
      openIssuesInspected: issues.length,
    }),
  )

  if (truncated.issues || truncated.prs || truncated.mergedDevPrs) {
    const parts = []
    if (truncated.issues) parts.push(`first ${limit} open issues`)
    if (truncated.prs) parts.push(`first ${limit} open PRs`)
    if (truncated.mergedDevPrs) parts.push(`first ${limit} merged dev PRs`)
    lines.push('', '## Limited view', `Only the ${parts.join(' and ')} were inspected. Increase \`--limit\` for broader ranking.`)
  }

  lines.push('', '---', '**Next step (manual):** choose an issue, ensure branch `*/issue-<N>-*`, then `/issue-lane <N>`.')

  return `${lines.join('\n')}\n`
}

function usage() {
  return [
    'Usage: node skills/issue-next/scripts/rank-issues.mjs [--root PATH] [--repo owner/repo] [--limit N]',
    '',
    'Environment for tests (requires ISSUE_NEXT_FIXTURE=1):',
    '  ISSUE_NEXT_FIXTURE=1',
    '  ISSUE_NEXT_REPO=owner/repo',
    '  ISSUE_NEXT_ISSUES_JSON=[...]',
    '  ISSUE_NEXT_PRS_JSON=[...]',
    '  ISSUE_NEXT_MERGED_DEV_PRS_JSON=[...]',
    '  ISSUE_NEXT_LIMIT=100',
    '',
    'The ranker fetches one extra issue, open PR, and merged dev PR beyond the limit to report truncated views.',
  ].join('\n')
}

export async function main(argv = process.argv.slice(2), env = process.env) {
  try {
    const args = parseArgs(argv)
    if (args.help) {
      process.stdout.write(`${usage()}\n`)
      return 0
    }

    const gitRoot = resolveGitRoot(args.root, env)
    const repo = resolveRepo({ ...args, root: gitRoot }, env)
    const issuesResult = fetchIssues(repo, args.limit, env, gitRoot)
    const prsResult = fetchPrs(repo, args.limit, env, gitRoot)
    const mergedDevPrsResult = fetchMergedDevPrs(repo, args.limit, env, gitRoot)
    const { overlay, overlayPath } = loadOverlay(gitRoot)
    const gates = resolveStartGates(overlay, overlayPath)
    const laneStates = loadLaneStates(gitRoot)

    const declaredTracks = resolveDeclaredTracks(overlay, overlayPath)
    if (declaredTracks && declaredTracks.size) {
      const analyses = issuesResult.items.map((issue) => ({
        number: Number(issue.number),
        track: planningTrack(issue),
      }))
      for (const analysis of analyses) {
        if (analysis.track !== UNCLASSIFIED_TRACK && !declaredTracks.has(analysis.track)) {
          process.stderr.write(`issue-next: warning: issue #${analysis.number} uses undeclared track "${analysis.track}" (not in ${overlayPath} tracks)\n`)
        }
      }
    }

    process.stdout.write(formatReport({
      repo,
      issues: issuesResult.items,
      prs: prsResult.items,
      mergedDevPrs: mergedDevPrsResult.items,
      gates,
      laneStates,
      limit: args.limit,
      truncated: { issues: issuesResult.truncated, prs: prsResult.truncated, mergedDevPrs: mergedDevPrsResult.truncated },
    }))
    return 0
  } catch (error) {
    console.error(error.message)
    return 1
  }
}

const isMain = process.argv[1] && resolve(process.argv[1]) === resolve(fileURLToPath(import.meta.url))
if (isMain) process.exit(await main())
