---
name: auto-squash
description: Use when a PR should be processed in repeated review passes, waiting for a quiet window between runs and stopping only when no unresolved review threads remain.
allowed-tools:
  - Bash
user-invocable: true
---

# Auto Squash

Use this when `pr-scan -> pr-fix -> pr-resolve` should run as repeated fresh-context passes instead of one long loop node.

## Run

```bash
node "${AGENTS_SKILLS_DIR:-$HOME/.agents/skills}/auto-squash/scripts/review-cycle.js" run --workflow auto-squash --state-file .archon/.state/review-cycle.json --quiet-state-file .archon/.state/review-bots.json --quiet-window-seconds 420 --timeout-seconds 1800 --poll-interval-seconds 30
```

## Workflow Contract

- The workflow should start with a `check-convos` script node using `runtime: bun`.
- `scripts/review-convo-check.mjs` delegates to the Node driver so the review-cycle logic runs on Node 22+.
- Downstream nodes should run only when `"$check-convos.output == 'CONTINUE'"`.

## Stop Condition

- `STOP` means the PR has zero unresolved review threads.
- The external driver exits immediately after a workflow run whose `check-convos` signal is `STOP`.
- `CONTINUE` means there are still unresolved review threads, so the driver waits for the next quiet window and runs the workflow again.
