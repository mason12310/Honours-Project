#!/usr/bin/env node
import assert from 'node:assert/strict'
import { mkdirSync, mkdtempSync, symlinkSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import {
  bucketIssue,
  escapeMarkdown,
  loadLaneStates,
  loadRepoOverlay,
  resolveStartGateConfig,
  sanitizeUntrustedText,
} from './workflow-data.mjs'

const root = mkdtempSync(join(tmpdir(), 'workflow-data.'))
mkdirSync(join(root, '.context'), { recursive: true })
writeFileSync(join(root, '.context', 'issue-7-lane-state.json'), '{"issue":7,"phase":"executing"}')
writeFileSync(join(root, '.context', 'issue-8-lane-state.json'), '{"issue":9,"phase":"bad phase"}')
writeFileSync(join(root, '.context', 'issue-9-lane-state.json'), '{"issue":9,"phase":"done"}')
writeFileSync(join(root, '.context', 'issue-10-lane-state.json'), '{"issue":10,"phase":"Done"}')
writeFileSync(join(root, '.context', 'issue-11-lane-state.json'), '{"issue":11,"phase":" done\\n"}')
writeFileSync(join(root, '.context', 'ignore.json'), '{}')

assert.equal(sanitizeUntrustedText('\u001b[31mHello\u001b[0m\nWorld'), 'Hello World')
assert.equal(escapeMarkdown('A | <B> `C`'), 'A \\| &lt;B&gt; \\`C\\`')

const defaultGates = resolveStartGateConfig({})
assert.deepEqual(defaultGates.requireLabels, ['status:ready'])
assert.deepEqual(defaultGates.blockLabels, ['agent:needs-human', 'status:merged-dev'])
assert.equal(defaultGates.requirePriorityLabel, true)

const overlayGates = resolveStartGateConfig({
  startGates: {
    requireLabels: ['queued'],
    blockLabels: ['blocked'],
    requirePriorityLabel: false,
  },
})
assert.deepEqual(overlayGates.requireLabels, ['queued'])
assert.deepEqual(overlayGates.blockLabels, ['agent:needs-human', 'status:merged-dev', 'blocked'])
assert.equal(overlayGates.requirePriorityLabel, false)

assert.equal(bucketIssue({ labels: ['queued'] }, overlayGates).bucket, 'lane-ready')
assert.equal(bucketIssue({ labels: ['queued', 'blocked'] }, overlayGates).bucket, 'blocked')
assert.deepEqual(bucketIssue({ labels: ['status:ready', 'status:merged-dev', 'priority:P1'] }, defaultGates), {
  bucket: 'blocked',
  reason: 'blocked label `status:merged-dev`',
})
assert.equal(bucketIssue({ labels: ['priority:P1'] }, defaultGates).bucket, 'not-ready')

const states = loadLaneStates(root, () => {})
assert.equal(states.length, 2)
assert.deepEqual(states.map((state) => state.issue), [7, 8])
assert.deepEqual(states.map((state) => state.phase), ['executing', 'unknown'])

const outside = mkdtempSync(join(tmpdir(), 'workflow-data-outside.'))
mkdirSync(join(outside, 'issue-lane'), { recursive: true })
writeFileSync(join(outside, 'issue-lane', 'repo.json'), '{"tracks":[{"name":"outside"}]}')
const symlinkOverlayRoot = mkdtempSync(join(tmpdir(), 'workflow-data-overlay.'))
symlinkSync(join(outside, 'issue-lane'), join(symlinkOverlayRoot, '.issue-lane'))
assert.throws(
  () => loadRepoOverlay(symlinkOverlayRoot),
  /refusing symlink \.issue-lane/,
)

mkdirSync(join(outside, 'context'), { recursive: true })
writeFileSync(join(outside, 'context', 'issue-99-lane-state.json'), '{"issue":99,"phase":"executing"}')
const symlinkContextRoot = mkdtempSync(join(tmpdir(), 'workflow-data-context.'))
symlinkSync(join(outside, 'context'), join(symlinkContextRoot, '.context'))
assert.throws(
  () => loadLaneStates(symlinkContextRoot, () => {}),
  /refusing symlink \.context/,
)
console.log('workflow-data tests ok')
