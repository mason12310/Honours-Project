#!/usr/bin/env node
import { execFileSync } from 'node:child_process'
import { existsSync, readFileSync } from 'node:fs'
import {
  evaluateStartGates,
  formatStartGateError,
  labelNames,
} from './start-gates.mjs'
import { formatInlineCode } from './workflow-data.mjs'

function loadOverlay() {
  const path = '.issue-lane/repo.json'
  if (!existsSync(path)) return {}
  try {
    return JSON.parse(readFileSync(path, 'utf8'))
  } catch (error) {
    console.error(`report-start-gate-failure: invalid JSON at ${path}: ${error.message}`)
    process.exit(1)
  }
}

function usage() {
  console.error('usage: report-start-gate-failure.mjs <issue-number>')
  process.exit(2)
}

function blockerReferences(body) {
  const refs = new Set()
  const pattern = /\bBlocked\s+by\s+((?:#\d+[\s,;]*)+)/gi
  for (const match of String(body || '').matchAll(pattern)) {
    for (const ref of match[1].matchAll(/#(\d+)/g)) {
      refs.add(Number(ref[1]))
    }
  }
  return [...refs].sort((a, b) => a - b)
}

function gateMessage(error) {
  if (error.code === 'issue-not-open') {
    return `issue is ${error.state} (must be OPEN)`
  }
  return formatStartGateError(error)
}

function adviceFor(error) {
  if (error.code === 'blocked-label' && error.label === 'agent:needs-human') {
    return '- `agent:needs-human` requires human review before lane start.'
  }
  if (error.code === 'blocked-label' && error.label === 'status:merged-dev') {
    return '- `status:merged-dev` suggests stale issue state after a dev merge.'
  }
  if (error.code === 'blocked-label') {
    return `- Remove or resolve ${formatInlineCode(error.label)} only after the blocking condition is cleared.`
  }
  if (error.code === 'missing-required-label') {
    return '- Add required labels only after the issue is genuinely ready for a lane.'
  }
  if (error.code === 'priority-label-count') {
    return '- Keep exactly one `priority:P0`-`priority:P3` label before starting a lane.'
  }
  if (String(error.code || '').startsWith('invalid-overlay-')) {
    return '- Fix `.issue-lane/repo.json` before starting or overriding a lane.'
  }
  if (error.code === 'issue-not-open') {
    return '- Reopen or choose an open issue before starting a lane.'
  }
  return '- Review the start gate error before starting a lane.'
}

const [, , issueArg] = process.argv
if (!/^\d+$/.test(issueArg || '')) usage()

const gh = process.env.GH_CMD || 'gh'
let issue
try {
  const out = execFileSync(
    gh,
    ['issue', 'view', issueArg, '--json', 'number,title,state,labels,body,url'],
    { encoding: 'utf8' },
  )
  issue = JSON.parse(out)
} catch {
  console.error(`report-start-gate-failure: gh issue view ${issueArg} failed`)
  process.exit(1)
}

const errors = issue.state === 'OPEN'
  ? evaluateStartGates(issue, {}, loadOverlay())
  : [{ code: 'issue-not-open', state: issue.state }]
const refs = blockerReferences(issue.body)
const labels = labelNames(issue)
const lines = [
  `# Start gate advisory - #${issue.number}`,
  '',
  `Issue: [#${issue.number}](${issue.url}) - ${formatInlineCode(issue.title)}`,
  `State: ${formatInlineCode(issue.state)}`,
  `Labels: ${labels.length ? labels.map(formatInlineCode).join(', ') : '_none_'}`,
  '',
  `Result: ${errors.length ? 'blocked' : 'passes'}`,
]

if (errors.length) {
  lines.push('', '## Gate failures')
  for (const error of errors) lines.push(`- ${gateMessage(error)}`)

  lines.push('', '## Decision support')
  for (const line of [...new Set(errors.map(adviceFor))]) lines.push(line)
  for (const ref of refs) lines.push(`- Body references blocker issue ${formatInlineCode(`#${ref}`)}.`)
  lines.push('- Choose another lane-ready issue if this issue still requires human action.')
  lines.push('- Use `--allow-human-required` only after an operator explicitly approves that override for this lane start.')
} else {
  lines.push(
    '',
    `The issue currently passes start gates. Use \`check-issue-ready.mjs ${issue.number}\` before starting implementation.`,
  )
}

lines.push('', '_Read-only report: No branch, worktree, label, issue, PR, or lane-state changes were made._')

process.stdout.write(`${lines.join('\n')}\n`)
