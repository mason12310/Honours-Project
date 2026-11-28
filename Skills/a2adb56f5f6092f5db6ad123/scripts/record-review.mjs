#!/usr/bin/env node
import { spawnSync } from 'node:child_process'
import { mkdirSync, writeFileSync } from 'node:fs'

function usage() {
  return [
    'usage: record-review.mjs <issue-number> --critical N --important N --minor N',
    '',
    'Records the latest whole-change review result for an issue lane against the',
    'current git HEAD. Fails closed if the working tree is dirty. readyToMerge is',
    'derived from the counts: true when there are no Critical or Important',
    'findings. Minor findings are recorded but do not block readiness.',
  ].join('\n')
}

function parsePositiveInt(value, name) {
  if (!/^[1-9]\d*$/.test(String(value || ''))) {
    throw new Error(`${name} must be a positive integer`)
  }
  return Number(value)
}

function parseCount(value, name) {
  if (!/^\d+$/.test(String(value ?? ''))) {
    throw new Error(`${name} must be a non-negative integer`)
  }
  return Number(value)
}

function parseArgs(argv) {
  if (argv.includes('--help') || argv.includes('-h')) {
    return { help: true }
  }
  const issue = parsePositiveInt(argv[0], 'issue number')
  const out = { issue, critical: null, important: null, minor: null, help: false }
  for (let i = 1; i < argv.length; i += 1) {
    const arg = argv[i]
    if (arg === '--critical') out.critical = parseCount(argv[++i], '--critical')
    else if (arg === '--important') out.important = parseCount(argv[++i], '--important')
    else if (arg === '--minor') out.minor = parseCount(argv[++i], '--minor')
    else throw new Error(`unknown argument: ${arg}`)
  }
  for (const key of ['critical', 'important', 'minor']) {
    if (out[key] === null) throw new Error(`--${key} is required`)
  }
  return out
}

function run(command, args) {
  const result = spawnSync(command, args, { encoding: 'utf8' })
  if (result.error) {
    if (result.error.code === 'ENOENT' && command.endsWith('git')) {
      throw new Error('git not found')
    }
    throw result.error
  }
  if (result.status !== 0) {
    const stderr = (result.stderr || '').trim()
    throw new Error(`${command} ${args.join(' ')} failed${stderr ? `: ${stderr}` : ''}`)
  }
  return result.stdout
}

function main() {
  const git = process.env.GIT_CMD || 'git'
  let args
  try {
    args = parseArgs(process.argv.slice(2))
  } catch (error) {
    console.error(`record-review: ${error.message}`)
    console.error(usage())
    process.exit(2)
  }
  if (args.help) {
    console.log(usage())
    return
  }

  const dirty = run(git, ['status', '--porcelain']).trim()
  if (dirty !== '') {
    throw new Error('working tree is dirty; commit changes before recording the review')
  }

  const headSha = run(git, ['rev-parse', 'HEAD']).trim()
  const readyToMerge = args.critical === 0 && args.important === 0
  const record = {
    issue: args.issue,
    headSha,
    critical: args.critical,
    important: args.important,
    minor: args.minor,
    readyToMerge,
  }

  mkdirSync('.issue-lane', { recursive: true })
  writeFileSync(
    `.issue-lane/review-${args.issue}.json`,
    `${JSON.stringify(record, null, 2)}\n`,
  )

  console.log(
    `Ready to merge: ${readyToMerge ? 'yes' : 'no'}; ` +
      `Critical: ${args.critical}; Important: ${args.important}; Minor: ${args.minor}`,
  )
}

try {
  main()
} catch (error) {
  console.error(`record-review: ${error.message}`)
  process.exit(1)
}
