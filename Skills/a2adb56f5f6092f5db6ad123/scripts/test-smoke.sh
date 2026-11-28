#!/usr/bin/env bash
# Smoke test for the thin, superpowers-driven issue-lane skill.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
LANE="$(cd "$HERE/.." && pwd -P)"
ROOT="$(cd "$LANE/../.." && pwd -P)"
SKILL="$LANE/SKILL.md"

test -f "$SKILL" || { echo "missing SKILL.md" >&2; exit 1; }

node "$ROOT/skills/issue-lane/scripts/test-workflow-data.mjs"

# Frontmatter sanity
grep -q '^name: issue-lane$' "$SKILL" || { echo "SKILL.md name must be issue-lane" >&2; exit 1; }
grep -q 'disable-model-invocation: true' "$SKILL" || { echo "SKILL.md must keep disable-model-invocation" >&2; exit 1; }

# Drives the superpowers chain, in order
for ref in \
  'superpowers:using-git-worktrees' \
  'superpowers:writing-plans' \
  'superpowers:subagent-driven-development' \
  'superpowers:requesting-code-review' \
  'superpowers:verification-before-completion' \
  'superpowers:finishing-a-development-branch'; do
  grep -Fq "$ref" "$SKILL" || { echo "SKILL.md must drive $ref" >&2; exit 1; }
done

# Gate + issue-intake glue present
grep -Fq 'check-issue-ready.mjs' "$SKILL" || { echo "SKILL.md must invoke check-issue-ready.mjs" >&2; exit 1; }
grep -Fq 'report-start-gate-failure.mjs' "$SKILL" || { echo "SKILL.md must document report-start-gate-failure.mjs" >&2; exit 1; }
grep -Fq 'mark-merged-dev.mjs' "$SKILL" || { echo "SKILL.md must document mark-merged-dev.mjs" >&2; exit 1; }
grep -Fq 'issue-intake' "$SKILL" || { echo "SKILL.md must defer issue creation to issue-intake" >&2; exit 1; }
grep -Fq 'Closes #N' "$SKILL" || { echo "SKILL.md must require Closes #N in the PR" >&2; exit 1; }
grep -Fq -- '--skip-branch-check' "$SKILL" || { echo "SKILL.md must run a pre-branch gate with --skip-branch-check" >&2; exit 1; }
grep -Fq 'required branch pattern' "$SKILL" || { echo "SKILL.md must delegate branch selection via a required branch pattern" >&2; exit 1; }
grep -Fq 'Ready to merge: yes|no; Critical: N; Important: N; Minor: N' "$SKILL" || { echo "SKILL.md must require a ready-to-merge review gate summary with counts" >&2; exit 1; }
grep -Fq 'record-review.mjs' "$SKILL" || { echo "SKILL.md must record the review result via record-review.mjs" >&2; exit 1; }
grep -Fq 'Do not recompute or reset' "$SKILL" || { echo "SKILL.md must preserve review counts instead of recomputing zeros" >&2; exit 1; }
if grep -Fq 'zero unresolved Critical and' "$SKILL"; then
  echo "SKILL.md must not gate readiness only on unresolved Critical/Important findings" >&2
  exit 1
fi
grep -Fq 'check-ready-to-merge.mjs' "$SKILL" || { echo "SKILL.md must gate finishing via check-ready-to-merge.mjs" >&2; exit 1; }
grep -Fq 'unless this gate exits 0' "$SKILL" || { echo "SKILL.md must block finishing unless the finishing gate exits 0" >&2; exit 1; }
grep -Fq 'Final response summary' "$SKILL" || { echo "SKILL.md must require a final response summary" >&2; exit 1; }
grep -Fq '.issue-lane/repo.json' "$SKILL" || { echo "SKILL.md must inspect repo language config" >&2; exit 1; }
grep -Fq 'language` is `ko`' "$SKILL" || { echo "SKILL.md must document Korean summary language" >&2; exit 1; }
grep -Fq 'must not create a GitHub issue comment' "$SKILL" || { echo "SKILL.md must keep summary final-response only" >&2; exit 1; }
grep -Fq 'could not be read' "$SKILL" || { echo "SKILL.md must document malformed repo config fallback" >&2; exit 1; }

# issue-lane should own the issue invariant, not duplicate worktree mechanics.
if grep -nE 'git branch -m|current repo checkout|Runs in the current repo checkout|Conductor workspace|Create or select a separate worktree' "$SKILL"; then
  echo "SKILL.md must not duplicate branch rename or checkout-specific worktree procedure" >&2
  exit 1
fi

# No stale CLI-worker / Codex / pipeline machinery. The "No CLI-worker / Codex"
# disclaimer lines (which state the *absence* of that machinery) are allowed.
if grep -vE 'No CLI-worker' "$SKILL" | grep -nE 'run-cli-agent|codex|Codex|pipeline\.md|lane-state|reviewFirstPassApproved|deep-review'; then
  echo "SKILL.md must not reference removed worker/pipeline machinery" >&2; exit 1
fi

# Surviving scripts exist; check gate + its test run
test -f "$LANE/scripts/start-gates.mjs" || { echo "start-gates.mjs must survive (issue-intake imports it)" >&2; exit 1; }
test -f "$LANE/scripts/check-issue-ready.mjs" || { echo "check-issue-ready.mjs must exist" >&2; exit 1; }
test -f "$LANE/scripts/report-start-gate-failure.mjs" || { echo "report-start-gate-failure.mjs must exist" >&2; exit 1; }
test -f "$LANE/scripts/mark-merged-dev.mjs" || { echo "mark-merged-dev.mjs must exist" >&2; exit 1; }
test -f "$LANE/scripts/record-review.mjs" || { echo "record-review.mjs must exist" >&2; exit 1; }
test -f "$LANE/scripts/check-ready-to-merge.mjs" || { echo "check-ready-to-merge.mjs must exist" >&2; exit 1; }
test -f "$LANE/references/start-gates-api.md" || { echo "start-gates-api.md must survive" >&2; exit 1; }
bash "$LANE/scripts/test-check-issue-ready.sh" >/dev/null
bash "$LANE/scripts/test-report-start-gate-failure.sh" >/dev/null
bash "$LANE/scripts/test-mark-merged-dev.sh" >/dev/null
bash "$LANE/scripts/test-record-review.sh" >/dev/null
bash "$LANE/scripts/test-check-ready-to-merge.sh" >/dev/null

echo "issue-lane smoke: passed"
