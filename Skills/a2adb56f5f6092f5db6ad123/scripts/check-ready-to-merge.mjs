#!/usr/bin/env node
import { spawnSync } from 'node:child_process'
import { existsSync, readFileSync } from 'node:fs'

function usage() {
  return [
    'usage: check-ready-to-merge.mjs <issue-number>',
    '',
    'Finishing gate for issue-lane. Fails closed unless a recorded review for the',
    'issue exists, matches the current HEAD, the working tree is clean, and the',
    'recorded result is readyToMerge.',
  ].join('\n')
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

function shortSha(sha) {
  return String(sha || '').slice(0, 8)
}

function main() {
  const git = process.env.GIT_CMD || 'git'
  const [, , issueArg, ...rest] = process.argv
  if (issueArg === '--help' || issueArg === '-h') {
    console.log(usage())
    return
  }
  if (!/^[1-9]\d*$/.test(issueArg || '') || rest.length > 0) {
    console.error('check-ready-to-merge: issue number must be a positive integer')
    console.error(usage())
    process.exit(2)
  }
  const issue = Number(issueArg)
  const path = `.issue-lane/review-${issue}.json`

  if (!existsSync(path)) {
    throw new Error(
      `no recorded review for issue #${issue}; run requesting-code-review then record-review.mjs`,
    )
  }

  let record
  try {
    record = JSON.parse(readFileSync(path, 'utf8'))
  } catch (error) {
    throw new Error(`invalid review file ${path}: ${error.message}`)
  }

  const headSha = run(git, ['rev-parse', 'HEAD']).trim()
  if (record.headSha !== headSha) {
    throw new Error(
      `review is stale: HEAD moved since review ` +
        `(recorded ${shortSha(record.headSha)}, current ${shortSha(headSha)}); re-review and re-record`,
    )
  }

  const dirty = run(git, ['status', '--porcelain']).trim()
  if (dirty !== '') {
    throw new Error('review is stale: uncommitted changes since review; commit and re-review')
  }

  if (record.readyToMerge !== true) {
    throw new Error(
      `not ready to merge: ` +
        `Critical: ${record.critical}; Important: ${record.important}; Minor: ${record.minor}`,
    )
  }

  console.log(
    `check-ready-to-merge: issue #${issue} ready to merge ` +
      `(Critical: ${record.critical}; Important: ${record.important}; ` +
      `Minor: ${record.minor}) at ${shortSha(headSha)}`,
  )
}

try {
  main()
} catch (error) {
  console.error(`check-ready-to-merge: ${error.message}`)
  process.exit(1)
}
