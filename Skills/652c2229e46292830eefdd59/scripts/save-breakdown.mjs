#!/usr/bin/env node
import {
  constants,
  existsSync,
  lstatSync,
  mkdirSync,
  readFileSync,
  realpathSync,
  writeFileSync,
} from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, isAbsolute, join, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  escapeMarkdown,
  loadRepoOverlay,
  resolveStartGateConfig,
  sanitizeUntrustedText,
} from '../../issue-lane/scripts/workflow-data.mjs'
import { evaluateStartGates, formatStartGateErrors } from '../../issue-lane/scripts/start-gates.mjs'

const PRIORITIES = new Set(['P0', 'P1', 'P2', 'P3'])
const ISO_UTC_RE = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{3})?Z$/
const TRACK_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/
const REPO_RE = /^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/
const LABEL_CONTROL_RE = /[,\r\n\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069\ufeff]/
const MAX_DRAFTS_JSON_BYTES = 256 * 1024

function isMain(url) {
  return fileURLToPath(url) === process.argv[1]
}

function usage() {
  return `Usage: save-breakdown.mjs --repo owner/repo --created 2026-06-17T12:34:56Z --feature-title "Feature title" --context "Context" --default-priority P2 --drafts-json drafts.json

Options:
  --root PATH
  --repo OWNER/REPO
  --created ISO_UTC
  --feature-title TITLE
  --context TEXT
  --constraints TEXT
  --out-of-scope TEXT
  --default-priority P0|P1|P2|P3
  --track TRACK
  --drafts-json PATH
  --help`
}

function requireValue(argv, index, name) {
  const value = argv[index + 1]
  if (!value || value.startsWith('--')) throw new Error(`feature-breakdown: ${name} requires a value`)
  return value
}

function parseArgs(argv, env = process.env) {
  const out = {
    root: resolve(process.cwd()),
    repo: '',
    created: '',
    featureTitle: '',
    context: '',
    constraints: '',
    outOfScope: '',
    defaultPriority: '',
    track: '',
    draftsJson: '',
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
    } else if (arg === '--created') {
      out.created = requireValue(argv, i, '--created')
      i += 1
    } else if (arg === '--feature-title') {
      out.featureTitle = requireValue(argv, i, '--feature-title')
      i += 1
    } else if (arg === '--context') {
      out.context = requireValue(argv, i, '--context')
      i += 1
    } else if (arg === '--constraints') {
      out.constraints = requireValue(argv, i, '--constraints')
      i += 1
    } else if (arg === '--out-of-scope') {
      out.outOfScope = requireValue(argv, i, '--out-of-scope')
      i += 1
    } else if (arg === '--default-priority') {
      out.defaultPriority = requireValue(argv, i, '--default-priority')
      i += 1
    } else if (arg === '--track') {
      out.track = requireValue(argv, i, '--track')
      i += 1
    } else if (arg === '--drafts-json') {
      out.draftsJson = requireValue(argv, i, '--drafts-json')
      i += 1
    } else if (arg === '--help' || arg === '-h') {
      out.help = true
    } else {
      throw new Error(`feature-breakdown: unknown argument ${arg}`)
    }
  }

  return out
}

function requireNonEmpty(value, name) {
  const text = sanitizeUntrustedText(value)
  if (!text) throw new Error(`feature-breakdown: ${name} is required`)
  return text
}

function validateRepo(value) {
  const repo = requireNonEmpty(value, '--repo')
  if (!REPO_RE.test(repo)) throw new Error('feature-breakdown: --repo must be owner/repo')
  return repo
}

function validateCreated(value) {
  const created = requireNonEmpty(value, '--created')
  if (!ISO_UTC_RE.test(created)) {
    throw new Error('feature-breakdown: --created must be a strict ISO UTC timestamp ending in Z')
  }
  const date = new Date(created)
  if (Number.isNaN(date.valueOf())) {
    throw new Error('feature-breakdown: --created must be a valid ISO UTC timestamp')
  }
  const normalized = date.toISOString()
  const comparable = created.includes('.') ? created : created.replace('Z', '.000Z')
  if (normalized !== comparable) {
    throw new Error('feature-breakdown: --created must be a valid ISO UTC timestamp')
  }
  return created
}

function kebab(value, name) {
  const slug = sanitizeUntrustedText(value)
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .replace(/-{2,}/g, '-')
  if (!slug) throw new Error(`feature-breakdown: ${name} must contain letters or numbers`)
  return slug
}

function normalizeTrack(value) {
  const raw = sanitizeUntrustedText(value)
  if (!raw) return ''
  const track = raw.startsWith('track:') ? raw.slice('track:'.length).trim() : raw
  if (!TRACK_RE.test(track)) throw new Error('feature-breakdown: --track must be kebab-case')
  return track
}

function isPathInside(realChild, realRoot) {
  const rel = relative(realRoot, realChild)
  return rel === '' || (!rel.startsWith('..') && !isAbsolute(rel))
}

function safeRealRoot(path, name) {
  try {
    return realpathSync(path)
  } catch (error) {
    throw new Error(`feature-breakdown: ${name} does not exist: ${error.message}`)
  }
}

function assertSafeContextPath(root, { create = false } = {}) {
  const contextPath = join(root, '.context')
  return assertSafeDirectoryUnderRoot(root, contextPath, { create })
}

function assertSafeDirectoryUnderRoot(root, directoryPath, { create = false } = {}) {
  const realRoot = safeRealRoot(root, '--root')

  if (existsSync(directoryPath)) {
    const stat = lstatSync(directoryPath)
    if (stat.isSymbolicLink() || !stat.isDirectory()) {
      throw new Error('feature-breakdown: refusing unsafe .context path')
    }
    const realDirectory = realpathSync(directoryPath)
    if (!isPathInside(realDirectory, realRoot)) {
      throw new Error('feature-breakdown: refusing unsafe .context path')
    }
    return directoryPath
  }

  if (create) {
    mkdirSync(directoryPath, { recursive: false, mode: constants.S_IRWXU })
    const stat = lstatSync(directoryPath)
    const realDirectory = realpathSync(directoryPath)
    if (!stat.isDirectory() || stat.isSymbolicLink() || !isPathInside(realDirectory, realRoot)) {
      throw new Error('feature-breakdown: refusing unsafe .context path')
    }
  }
  return directoryPath
}

function assertSafeOutputDirs(root, { create = false } = {}) {
  const contextPath = assertSafeContextPath(root, { create })
  const breakdownsPath = join(contextPath, 'feature-breakdowns')
  if (create || existsSync(breakdownsPath)) {
    assertSafeDirectoryUnderRoot(root, breakdownsPath, { create })
  }
  return { contextPath, breakdownsPath }
}

function assertSafeDraftsJsonPath(path, root) {
  const draftsPath = requireNonEmpty(path, '--drafts-json')
  let rawStat
  try {
    rawStat = lstatSync(draftsPath)
  } catch (error) {
    throw new Error(`feature-breakdown: --drafts-json must be a regular file: ${error.message}`)
  }
  if (!rawStat.isFile()) throw new Error('feature-breakdown: --drafts-json must be a regular file')
  if (rawStat.size > MAX_DRAFTS_JSON_BYTES) {
    throw new Error(`feature-breakdown: --drafts-json exceeds ${MAX_DRAFTS_JSON_BYTES} bytes`)
  }

  const realDrafts = realpathSync(draftsPath)
  const realRoot = safeRealRoot(root, '--root')
  const allowedRoots = [realRoot, realpathSync(tmpdir())]
  const contextPath = join(root, '.context')
  if (existsSync(contextPath)) {
    assertSafeContextPath(root)
    allowedRoots.push(realpathSync(contextPath))
  }
  if (!allowedRoots.some((allowedRoot) => isPathInside(realDrafts, allowedRoot))) {
    throw new Error('feature-breakdown: --drafts-json path must be under the repo root, .context, or system temp')
  }
  return draftsPath
}

function readDrafts(path, root) {
  const draftsPath = assertSafeDraftsJsonPath(path, root)
  let parsed
  try {
    parsed = JSON.parse(readFileSync(draftsPath, 'utf8'))
  } catch (error) {
    throw new Error(`feature-breakdown: invalid drafts JSON: ${error.message}`)
  }
  return parsed
}

function requireDraftText(draft, field, index) {
  return requireNonEmpty(draft?.[field], `draft ${index} ${field}`)
}

function validateDrafts(value) {
  if (!Array.isArray(value)) throw new Error('feature-breakdown: drafts JSON must be an array')
  if (value.length < 2 || value.length > 7) {
    throw new Error('feature-breakdown: expected 2 to 7 draft issues')
  }

  return value.map((draft, arrayIndex) => {
    const index = arrayIndex + 1
    if (!draft || typeof draft !== 'object' || Array.isArray(draft)) {
      throw new Error(`feature-breakdown: draft ${index} must be an object`)
    }
    const acceptance = draft.acceptance
    if (!Array.isArray(acceptance) || acceptance.length < 2 || acceptance.length > 4) {
      throw new Error(`feature-breakdown: draft ${index} acceptance must contain 2 to 4 items`)
    }
    const acceptanceItems = acceptance.map((item, itemIndex) => {
      const text = sanitizeUntrustedText(item)
      if (!text) throw new Error(`feature-breakdown: draft ${index} acceptance item ${itemIndex + 1} is required`)
      return text
    })
    if (draft.labels != null && !Array.isArray(draft.labels)) {
      throw new Error(`feature-breakdown: draft ${index} labels must be an array`)
    }
    const labels = Array.isArray(draft.labels)
      ? draft.labels.map((label, labelIndex) => normalizeDraftLabel(label, index, labelIndex + 1))
      : []

    return {
      title: requireDraftText(draft, 'title', index),
      summary: requireDraftText(draft, 'summary', index),
      evidence: requireDraftText(draft, 'evidence', index),
      expected: requireDraftText(draft, 'expected', index),
      dependencies: requireDraftText(draft, 'dependencies', index),
      acceptance: acceptanceItems,
      labels,
    }
  })
}

function normalizeDraftLabel(value, draftIndex, labelIndex) {
  if (typeof value !== 'string' || !value.trim()) {
    throw new Error(`feature-breakdown: draft ${draftIndex} label ${labelIndex} must be a non-empty string`)
  }
  if (LABEL_CONTROL_RE.test(value)) {
    throw new Error(
      `feature-breakdown: draft ${draftIndex} label ${labelIndex} must not contain commas, newlines, or control characters`,
    )
  }
  const label = value.trim()
  if (label.startsWith('track:') && !TRACK_RE.test(label.slice('track:'.length))) {
    throw new Error(`feature-breakdown: draft ${draftIndex} label ${labelIndex} malformed track label`)
  }
  if (label.startsWith('priority:') && !/^priority:P[0-3]$/.test(label)) {
    throw new Error(`feature-breakdown: draft ${draftIndex} label ${labelIndex} unsupported priority label`)
  }
  return label
}

function loadOverlay(root) {
  try {
    const { overlay } = loadRepoOverlay(root)
    if (!overlay || typeof overlay !== 'object' || Array.isArray(overlay)) {
      throw new Error('repo.json must be an object')
    }
    resolveStartGateConfig(overlay)
    return overlay
  } catch (error) {
    throw new Error(`feature-breakdown: invalid repo overlay: ${error.message}`)
  }
}

function pushUnique(labels, label) {
  const normalized = sanitizeUntrustedText(label)
  if (!normalized) return
  if (!labels.includes(normalized)) labels.push(normalized)
}

function normalizeLabels(draft, gates, overlay, defaultPriority, track, index) {
  const labels = []
  for (const label of gates.requireLabels) pushUnique(labels, label)
  if (gates.requirePriorityLabel) pushUnique(labels, `priority:${defaultPriority}`)
  if (track) pushUnique(labels, `track:${track}`)
  for (const label of draft.labels) pushUnique(labels, label)

  for (const label of labels) {
    if (gates.blockLabels.includes(label)) {
      throw new Error(`feature-breakdown: draft ${index} label "${label}" blocks start`)
    }
  }

  const errors = evaluateStartGates({ labels }, {}, overlay)
  if (errors.length) {
    throw new Error(
      `feature-breakdown: draft ${index} labels failed start gates: ${formatStartGateErrors(errors).join('; ')}`,
    )
  }
  return labels
}

function timestampSlug(created, featureSlug) {
  const match = created.match(/^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.\d{3})?Z$/)
  return `${match[1]}${match[2]}${match[3]}-${match[4]}${match[5]}${match[6]}-${featureSlug}`
}

function renderOptionalSection(title, value) {
  const text = sanitizeUntrustedText(value)
  if (!text) return []
  return [`## ${title}`, '', escapeMarkdown(text), '']
}

function renderMarkdown(input, drafts) {
  const lines = [
    '---',
    'schema: issue-lanes/feature-breakdown/v1',
    `feature: ${input.featureSlug}`,
    `created: ${input.created}`,
    'source: user-request',
    'status: draft',
    `repo: ${input.repo}`,
    '---',
    '',
    `# Feature Breakdown: ${escapeMarkdown(input.featureTitle)}`,
    '',
    '## Context',
    '',
    escapeMarkdown(input.context),
    '',
    ...renderOptionalSection('Constraints', input.constraints),
    ...renderOptionalSection('Out of Scope', input.outOfScope),
    '## Draft Issues',
    '',
  ]

  drafts.forEach((draft, index) => {
    lines.push(
      `### ${index + 1}. ${escapeMarkdown(draft.title)}`,
      `- Summary: ${escapeMarkdown(draft.summary)}`,
      `- Evidence: ${escapeMarkdown(draft.evidence)}`,
      `- Expected outcome: ${escapeMarkdown(draft.expected)}`,
      '- Acceptance:',
    )
    for (const item of draft.acceptance) lines.push(`  - [ ] ${escapeMarkdown(item)}`)
    lines.push(
      `- Suggested labels: ${draft.labels.map(escapeMarkdown).join(', ')}`,
      `- Dependencies: ${escapeMarkdown(draft.dependencies)}`,
      '- Creation status: pending',
      '',
    )
  })

  lines.push('## Created issues', '', 'None.', '')
  return lines.join('\n')
}

export function buildBreakdown(args, env = process.env) {
  const parsed = parseArgs(args, env)
  if (parsed.help) return { help: true, usage: usage() }

  const repo = validateRepo(parsed.repo)
  const created = validateCreated(parsed.created)
  const featureTitle = requireNonEmpty(parsed.featureTitle, '--feature-title')
  const context = requireNonEmpty(parsed.context, '--context')
  const featureSlug = kebab(featureTitle, '--feature-title')
  const defaultPriority = requireNonEmpty(parsed.defaultPriority, '--default-priority')
  if (!PRIORITIES.has(defaultPriority)) {
    throw new Error('feature-breakdown: --default-priority must be one of P0, P1, P2, P3')
  }
  const track = normalizeTrack(parsed.track)
  const overlay = loadOverlay(parsed.root)
  const gates = resolveStartGateConfig(overlay)
  const { breakdownsPath } = assertSafeOutputDirs(parsed.root)
  const drafts = validateDrafts(readDrafts(parsed.draftsJson, parsed.root)).map((draft, index) => ({
    ...draft,
    labels: normalizeLabels(draft, gates, overlay, defaultPriority, track, index + 1),
  }))

  const slug = `${timestampSlug(created, featureSlug)}.md`
  const relativePath = join('.context', 'feature-breakdowns', slug)
  const outputPath = join(breakdownsPath, slug)
  const markdown = renderMarkdown({
    ...parsed,
    repo,
    created,
    featureTitle,
    context,
    constraints: parsed.constraints,
    outOfScope: parsed.outOfScope,
    featureSlug,
  }, drafts)

  return { help: false, root: parsed.root, outputPath, relativePath, markdown }
}

export function saveBreakdown(argv, env = process.env) {
  const result = buildBreakdown(argv, env)
  if (result.help) {
    console.log(result.usage)
    return 0
  }
  assertSafeOutputDirs(result.root, { create: true })
  assertSafeDirectoryUnderRoot(result.root, dirname(result.outputPath))
  try {
    writeFileSync(result.outputPath, result.markdown, {
      flag: 'wx',
      mode: constants.S_IRUSR | constants.S_IWUSR,
    })
  } catch (error) {
    if (error.code === 'EEXIST') {
      throw new Error('feature-breakdown: refusing to overwrite existing draft')
    }
    throw error
  }
  console.log(`feature-breakdown: wrote ${result.relativePath}`)
  return 0
}

if (isMain(import.meta.url)) {
  try {
    process.exitCode = saveBreakdown(process.argv.slice(2), process.env)
  } catch (error) {
    console.error(error.message)
    process.exitCode = 1
  }
}
