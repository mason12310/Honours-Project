import { existsSync, lstatSync, readFileSync, readdirSync, realpathSync } from 'node:fs'
import { isAbsolute, join, relative } from 'node:path'
import { evaluateStartGates, labelNames } from './start-gates.mjs'

export { labelNames } from './start-gates.mjs'

const MAX_REPO_FILE_BYTES = 64 * 1024
const LANE_PHASE_PATTERN = /^(planning|execution-pending|executing|reviewing|fixing|pr-gate|done)$/
const TRACK_NAME_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/
const TRACK_LABEL_RE = /^track:(.+)$/
export const UNCLASSIFIED_TRACK = 'unclassified'

export function sanitizeUntrustedText(value) {
  return String(value ?? '')
    .replace(/\u001b\][^\u0007]*(?:\u0007|\u001b\\)/g, '')
    .replace(/\u001b\[[0-?]*[ -/]*[@-~]/g, '')
    .replace(/[\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069\ufeff]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
}

export function escapeMarkdown(value) {
  return sanitizeUntrustedText(value)
    .replace(/\\/g, '\\\\')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/\|/g, '\\|')
    .replace(/([`*_{}\[\]()#+.!])/g, '\\$1')
}

export function formatInlineCode(value) {
  const text = sanitizeUntrustedText(value)
  const runs = text.match(/`+/g) || []
  const delimiter = '`'.repeat(Math.max(1, ...runs.map((run) => run.length + 1)))
  const padding = text.startsWith('`') || text.endsWith('`') ? ' ' : ''
  return `${delimiter}${padding}${text}${padding}${delimiter}`
}

export function validTrackLabels(issue) {
  return labelNames(issue)
    .map((label) => label.match(TRACK_LABEL_RE)?.[1]?.trim() || '')
    .filter((track) => TRACK_NAME_RE.test(track))
}

export function malformedTrackLabels(issue) {
  return labelNames(issue).filter((label) => {
    if (!label.startsWith('track:')) return false
    const track = label.slice('track:'.length).trim()
    return !TRACK_NAME_RE.test(track)
  })
}

export function planningTrack(issue) {
  return validTrackLabels(issue)[0] || UNCLASSIFIED_TRACK
}

export function isConfidentTrack(track) {
  return track !== UNCLASSIFIED_TRACK
}

export function resolveDeclaredTracks(overlay = {}) {
  const tracks = overlay.tracks
  if (tracks === undefined) return null
  if (!Array.isArray(tracks)) throw new Error('tracks must be an array')
  const names = []
  for (const entry of tracks) {
    const name = typeof entry === 'string' ? entry : entry?.name
    if (typeof name !== 'string' || !name.trim()) throw new Error('each track needs a non-empty name')
    names.push(name.trim())
  }
  return new Set(names.filter((name) => TRACK_NAME_RE.test(name)))
}

function validStringArray(value) {
  return Array.isArray(value) && value.every((item) => typeof item === 'string' && item.trim())
}

function uniqueStrings(values) {
  return [...new Set(values.map(String))]
}

export function resolveStartGateConfig(overlay = {}) {
  const gates = overlay.startGates ?? {}
  if (typeof gates !== 'object' || Array.isArray(gates)) throw new Error('startGates must be an object')
  if (gates.requireLabels != null && (!validStringArray(gates.requireLabels) || gates.requireLabels.length === 0)) {
    throw new Error('startGates.requireLabels must be a non-empty array of non-empty strings')
  }
  if (gates.blockLabels != null && !validStringArray(gates.blockLabels)) {
    throw new Error('startGates.blockLabels must be an array of non-empty strings')
  }
  if (gates.requirePriorityLabel != null && typeof gates.requirePriorityLabel !== 'boolean') {
    throw new Error('startGates.requirePriorityLabel must be a boolean')
  }

  return {
    requireLabels: gates.requireLabels ? gates.requireLabels.map(String) : ['status:ready'],
    blockLabels: uniqueStrings(['agent:needs-human', 'status:merged-dev', ...(gates.blockLabels || [])]),
    requirePriorityLabel: gates.requirePriorityLabel === false ? false : true,
  }
}

export function bucketIssue(issue, gates) {
  const errors = evaluateStartGates({ labels: labelNames(issue) }, {}, { startGates: {
    requireLabels: gates.requireLabels,
    blockLabels: gates.blockLabels.filter((label) => label !== 'agent:needs-human' && label !== 'status:merged-dev'),
    requirePriorityLabel: gates.requirePriorityLabel,
  } })

  const blocked = errors.find((error) => error.code === 'blocked-label')
  if (blocked) return { bucket: 'blocked', reason: `blocked label ${formatInlineCode(blocked.label)}` }

  const missing = errors.find((error) => error.code === 'missing-required-label')
  if (missing) return { bucket: 'not-ready', reason: `missing label ${formatInlineCode(missing.label)}` }

  const priority = errors.find((error) => error.code === 'priority-label-count')
  if (priority) return { bucket: 'not-ready', reason: `expected exactly one priority label; found ${priority.count}` }

  const invalid = errors[0]
  if (invalid) return { bucket: 'not-ready', reason: `start gate error ${formatInlineCode(invalid.code)}` }
  return { bucket: 'lane-ready', reason: 'lane-ready' }
}

export function readRepoFile(path) {
  const stat = lstatSync(path)
  if (!stat.isFile()) throw new Error(`refusing non-regular file ${path}`)
  if (stat.size > MAX_REPO_FILE_BYTES) throw new Error(`refusing oversized file ${path} (${stat.size} bytes)`)
  return readFileSync(path, 'utf8')
}

function isPathInsideRoot(realPath, realRoot) {
  const rel = relative(realRoot, realPath)
  return rel === '' || (!rel.startsWith('..') && !isAbsolute(rel))
}

function assertSafeRepoPath(root, path, label) {
  const realRoot = realpathSync(root)
  const stat = lstatSync(path)
  if (stat.isSymbolicLink()) throw new Error(`refusing symlink ${label} ${path}`)
  const realPath = realpathSync(path)
  if (!isPathInsideRoot(realPath, realRoot)) {
    throw new Error(`refusing ${label} outside repo root ${path}`)
  }
  return stat
}

function assertSafeRepoDir(root, path, label) {
  const stat = assertSafeRepoPath(root, path, label)
  if (!stat.isDirectory()) throw new Error(`refusing non-directory ${label} ${path}`)
}

function assertSafeRepoFile(root, path, label) {
  const stat = assertSafeRepoPath(root, path, label)
  if (!stat.isFile()) throw new Error(`refusing non-regular ${label} ${path}`)
}

export function loadRepoOverlay(root) {
  const issueLaneDir = join(root, '.issue-lane')
  const overlayPath = join(root, '.issue-lane', 'repo.json')
  if (existsSync(issueLaneDir)) assertSafeRepoDir(root, issueLaneDir, '.issue-lane')
  if (!existsSync(overlayPath)) return { overlay: {}, overlayPath }
  assertSafeRepoFile(root, overlayPath, '.issue-lane/repo.json')
  return { overlay: JSON.parse(readRepoFile(overlayPath)), overlayPath }
}

function sanitizeLanePhase(value) {
  const phase = sanitizeUntrustedText(value).toLowerCase()
  return LANE_PHASE_PATTERN.test(phase) ? phase : 'unknown'
}

export function parseLaneState(raw, filePath, warn = console.error) {
  const parsed = JSON.parse(raw)
  const numberFromFile = String(filePath).match(/issue-(\d+)-lane-state\.json$/)
  const fileIssue = numberFromFile ? Number(numberFromFile[1]) : NaN
  if (!Number.isInteger(fileIssue)) return null
  const phase = sanitizeLanePhase(parsed.phase)
  if (phase === 'done') return null
  if (parsed.issue != null && Number(parsed.issue) !== fileIssue) {
    warn(`warning: lane state ${filePath} issue field ${parsed.issue} does not match filename; using #${fileIssue}`)
  }
  return { issue: fileIssue, phase, file: filePath }
}

export function loadLaneStates(root, warn = console.error) {
  const contextDir = join(root, '.context')
  if (!existsSync(contextDir)) return []
  assertSafeRepoDir(root, contextDir, '.context')
  const states = []
  for (const name of readdirSync(contextDir)) {
    if (!/^issue-\d+-lane-state\.json$/.test(name)) continue
    const path = join(contextDir, name)
    try {
      assertSafeRepoFile(root, path, 'lane state')
      const state = parseLaneState(readRepoFile(path), path, warn)
      if (state) {
        state.file = relative(root, path)
        states.push(state)
      }
    } catch (error) {
      warn(`warning: skipping malformed lane state ${path}: ${error.message}`)
    }
  }
  return states.sort((a, b) => a.issue - b.issue)
}
