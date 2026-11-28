#!/usr/bin/env node
import { execFileSync } from 'node:child_process'
import { existsSync, readFileSync } from 'node:fs'
import { evaluateStartGates, formatStartGateErrors } from './start-gates.mjs'

function loadOverlay() {
  const path = '.issue-lane/repo.json'
  if (!existsSync(path)) return {}
  try {
    return JSON.parse(readFileSync(path, 'utf8'))
  } catch (error) {
    console.error(`check-issue-ready: invalid JSON at ${path}: ${error.message}`)
    process.exit(1)
  }
}

const [, , issueArg, ...flags] = process.argv
if (!/^\d+$/.test(issueArg || '')) {
  console.error('usage: check-issue-ready.mjs <issue-number> [--allow-unready] [--allow-human-required] [--skip-branch-check]')
  process.exit(2)
}
const N = issueArg
const skipBranchCheck = flags.includes('--skip-branch-check')
const gh = process.env.GH_CMD || 'gh'
const git = process.env.GIT_CMD || 'git'

let issue
try {
  const out = execFileSync(gh, ['issue', 'view', N, '--json', 'number,state,labels'], { encoding: 'utf8' })
  issue = JSON.parse(out)
} catch {
  console.error(`check-issue-ready: gh issue view ${N} failed`)
  process.exit(1)
}

if (issue.state !== 'OPEN') {
  console.error(`check-issue-ready: issue #${N} is ${issue.state} (must be OPEN)`)
  process.exit(1)
}

const errors = evaluateStartGates(issue, flags, loadOverlay())
if (errors.length) {
  console.error(formatStartGateErrors(errors).join('\n'))
  process.exit(1)
}

if (!skipBranchCheck) {
  let branch = process.env.BRANCH_OVERRIDE
  if (!branch) {
    branch = execFileSync(git, ['branch', '--show-current'], { encoding: 'utf8' }).trim()
  }
  if (!new RegExp(`(^|/)issue-${N}-`).test(branch)) {
    console.error(`check-issue-ready: current branch '${branch}' must match */issue-${N}-*`)
    process.exit(1)
  }

  console.log(`check-issue-ready: issue #${N} ready on branch ${branch}`)
} else {
  console.log(`check-issue-ready: issue #${N} ready; branch check skipped`)
}
