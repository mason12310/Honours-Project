#!/usr/bin/env node
import { spawnSync } from 'node:child_process'

function usage() {
  return [
    'usage: mark-merged-dev.mjs <issue-number> --pr <pr-number> [--repo owner/name] [--yes]',
    '',
    'Marks an issue as merged into dev after verifying the PR is merged into dev',
    'and has a structured GitHub closing reference for the issue.',
  ].join('\n')
}

function parsePositiveInt(value, name) {
  if (!/^[1-9]\d*$/.test(String(value || ''))) {
    throw new Error(`${name} must be a positive integer`)
  }
  return Number(value)
}

function parseArgs(argv) {
  if (argv.includes('--help') || argv.includes('-h')) {
    return { issue: null, pr: null, repo: null, yes: false, help: true }
  }

  const issue = parsePositiveInt(argv[0], 'issue number')
  const out = { issue, pr: null, repo: null, yes: false, help: false }

  for (let i = 1; i < argv.length; i += 1) {
    const arg = argv[i]
    if (arg === '--pr') out.pr = parsePositiveInt(argv[++i], '--pr')
    else if (arg === '--repo') {
      out.repo = argv[++i]
      if (!out.repo || out.repo.startsWith('--')) throw new Error('--repo requires owner/name')
    } else if (arg === '--yes') out.yes = true
    else if (arg === '--help' || arg === '-h') out.help = true
    else throw new Error(`unknown argument: ${arg}`)
  }

  if (!out.pr && !out.help) throw new Error('--pr is required')
  return out
}

function run(command, args) {
  const result = spawnSync(command, args, { encoding: 'utf8' })
  if (result.error) {
    if (result.error.code === 'ENOENT' && command === 'gh') {
      throw new Error('gh CLI not found; install gh and run `gh auth login`')
    }
    throw result.error
  }
  if (result.status !== 0) {
    const stderr = (result.stderr || '').trim()
    throw new Error(`${command} ${args.join(' ')} failed${stderr ? `: ${stderr}` : ''}`)
  }
  return result.stdout
}

function parseJson(text, label) {
  try {
    return JSON.parse(text)
  } catch (error) {
    throw new Error(`invalid JSON from ${label}: ${error.message}`)
  }
}

function closingIssueNumbers(pr) {
  return new Set(
    (pr.closingIssuesReferences || [])
      .map((ref) => Number(ref?.number))
      .filter(Number.isInteger),
  )
}

function assertMergedDevPr(pr, args) {
  if (Number(pr.number) !== args.pr) {
    throw new Error(`gh returned PR #${Number(pr.number)} while checking PR #${args.pr}`)
  }
  if (pr.state !== 'MERGED' || pr.baseRefName !== 'dev' || !pr.mergedAt) {
    throw new Error(`PR #${args.pr} is not merged into dev`)
  }
  if (!closingIssueNumbers(pr).has(args.issue)) {
    throw new Error(`PR #${args.pr} does not close issue #${args.issue}`)
  }
}

function repoArgs(repo) {
  return repo ? ['--repo', repo] : []
}

function main() {
  const gh = process.env.GH_CMD || 'gh'
  let args
  try {
    args = parseArgs(process.argv.slice(2))
  } catch (error) {
    console.error(`mark-merged-dev: ${error.message}`)
    console.error(usage())
    process.exit(2)
  }

  if (args.help) {
    console.log(usage())
    return
  }

  const prJson = run(gh, [
    'pr',
    'view',
    String(args.pr),
    '--json',
    'number,state,baseRefName,mergedAt,closingIssuesReferences',
    ...repoArgs(args.repo),
  ])
  const pr = parseJson(prJson, 'gh pr view')
  assertMergedDevPr(pr, args)

  const editArgs = [
    'issue',
    'edit',
    String(args.issue),
    '--remove-label',
    'status:ready',
    '--add-label',
    'status:merged-dev',
    ...repoArgs(args.repo),
  ]

  if (!args.yes) {
    console.log(`mark-merged-dev: would mark issue #${args.issue} as status:merged-dev from PR #${args.pr}`)
    console.log(`mark-merged-dev: rerun with --yes to execute: gh ${editArgs.join(' ')}`)
    return
  }

  run(gh, editArgs)
  console.log(`mark-merged-dev: marked issue #${args.issue} as status:merged-dev from PR #${args.pr}`)
}

try {
  main()
} catch (error) {
  console.error(`mark-merged-dev: ${error.message}`)
  process.exit(1)
}
