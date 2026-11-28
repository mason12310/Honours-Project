const PRIORITY_LABEL_RE = /^priority:P[0-3]$/
const DEFAULT_BLOCK_LABELS = ['agent:needs-human', 'status:merged-dev']

export function labelNames(issue) {
  return (issue.labels || [])
    .map((label) => (typeof label === 'string' ? label : label?.name))
    .map((name) => String(name || '').trim())
    .filter(Boolean)
}

/** @typedef {{ allowUnready?: boolean, allowHumanRequired?: boolean }} GateOptions */

/** @param {string[] | GateOptions} gateOptions */
export function normalizeGateOptions(gateOptions = {}) {
  if (Array.isArray(gateOptions)) {
    const set = new Set(gateOptions.map(String))
    return {
      allowUnready: set.has('--allow-unready'),
      allowHumanRequired: set.has('--allow-human-required'),
    }
  }
  return {
    allowUnready: gateOptions.allowUnready === true,
    allowHumanRequired: gateOptions.allowHumanRequired === true,
  }
}

function validStringArray(value) {
  return Array.isArray(value) && value.every((item) => typeof item === 'string' && item.trim())
}

/**
 * @param {object} issue
 * @param {string[] | GateOptions} gateOptions CLI flag array or structured options
 * @param {object} overlay
 */
export function evaluateStartGates(issue, gateOptions = {}, overlay = {}) {
  const { allowUnready, allowHumanRequired: allowHuman } = normalizeGateOptions(gateOptions)
  const names = labelNames(issue)
  const errors = []

  const gates = overlay.startGates ?? null
  const hasGates = gates != null
  const validGates = !hasGates || (typeof gates === 'object' && !Array.isArray(gates))
  if (!validGates) {
    errors.push({ code: 'invalid-overlay-start-gates' })
  }

  if (
    validGates &&
    gates != null &&
    Object.hasOwn(gates, 'requirePriorityLabel') &&
    typeof gates.requirePriorityLabel !== 'boolean'
  ) {
    errors.push({ code: 'invalid-overlay-require-priority-label' })
  }

  const requirePriorityLabel = !(
    validGates &&
    gates != null &&
    gates.requirePriorityLabel === false
  )
  if (requirePriorityLabel) {
    const priorityLabels = names.filter((name) => PRIORITY_LABEL_RE.test(name))
    if (priorityLabels.length !== 1) {
      errors.push({
        code: 'priority-label-count',
        count: priorityLabels.length,
        expected: ['priority:P0', 'priority:P1', 'priority:P2', 'priority:P3'],
      })
    }
  }

  const hasRequire = validGates && gates != null && Object.hasOwn(gates, 'requireLabels')
  const hasBlock = validGates && gates != null && Object.hasOwn(gates, 'blockLabels')
  const requireLabelsValid = !hasRequire || (validStringArray(gates.requireLabels) && gates.requireLabels.length > 0)
  const blockLabelsValid = !hasBlock || validStringArray(gates.blockLabels)

  if (!requireLabelsValid) {
    errors.push({ code: 'invalid-overlay-require-labels' })
  }
  if (!blockLabelsValid) {
    errors.push({ code: 'invalid-overlay-block-labels' })
  }

  const useOverlayRequire = hasRequire && requireLabelsValid
  const useOverlayBlock = hasBlock && blockLabelsValid
  let requireLabels = useOverlayRequire ? gates.requireLabels : []
  let blockLabels = useOverlayBlock ? gates.blockLabels : []

  if (!useOverlayRequire && !allowUnready) requireLabels = ['status:ready']
  if (!allowHuman) blockLabels = [...new Set([...DEFAULT_BLOCK_LABELS, ...blockLabels])]

  if (!allowUnready) {
    for (const label of requireLabels) {
      if (!names.includes(label)) {
        errors.push({ code: 'missing-required-label', label })
      }
    }
  }

  if (!allowHuman) {
    for (const label of blockLabels) {
      if (names.includes(label)) {
        errors.push({ code: 'blocked-label', label })
      }
    }
  }

  return errors
}

export function formatStartGateError(error, { style = 'plain' } = {}) {
  const prefix = style === 'lane' ? 'init-lane: ' : ''
  const unreadyHint = style === 'lane' ? ' (use --allow-unready to override)' : ''
  const humanHint = style === 'lane' ? ' (use --allow-human-required to override)' : ''

  if (error.code === 'priority-label-count') {
    return `${prefix}expected exactly one priority label priority:P0, priority:P1, priority:P2, or priority:P3; found ${error.count}`
  }
  if (error.code === 'invalid-overlay-start-gates') {
    return `${prefix}startGates must be an object`
  }
  if (error.code === 'invalid-overlay-require-labels') {
    return `${prefix}startGates.requireLabels must be a non-empty array of non-empty strings`
  }
  if (error.code === 'invalid-overlay-block-labels') {
    return `${prefix}startGates.blockLabels must be an array of non-empty strings`
  }
  if (error.code === 'invalid-overlay-require-priority-label') {
    return `${prefix}startGates.requirePriorityLabel must be a boolean`
  }
  if (error.code === 'missing-required-label') {
    return `${prefix}missing required label "${error.label}"${unreadyHint}`
  }
  if (error.code === 'blocked-label') {
    return `${prefix}label "${error.label}" blocks start${humanHint}`
  }
  return `${prefix}unknown start gate error: ${error.code || 'unknown'}`
}

export function formatStartGateErrors(errors, options = {}) {
  return errors.map((error) => formatStartGateError(error, options))
}
