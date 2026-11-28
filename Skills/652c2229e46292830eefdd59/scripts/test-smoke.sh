#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd -P)"
WRITER="$SCRIPT_DIR/save-breakdown.mjs"

bash -n "$SCRIPT_DIR/test-smoke.sh"

TMP="$(mktemp -d "${TMPDIR:-/tmp}/feature-breakdown-smoke.XXXXXX")"
cleanup() { rm -rf "$TMP"; }
trap cleanup EXIT

assert_has() {
  local file=$1
  local pattern=$2
  grep -Fq -- "$pattern" "$file" || {
    echo "missing pattern: $pattern" >&2
    sed -n '1,240p' "$file" >&2
    exit 1
  }
}

assert_not_has() {
  local file=$1
  local pattern=$2
  if grep -Fq -- "$pattern" "$file"; then
    echo "unexpected pattern: $pattern" >&2
    sed -n '1,240p' "$file" >&2
    exit 1
  fi
}

assert_command_fails_with() {
  local name=$1
  local pattern=$2
  shift 2
  local stdout="$TMP/${name}.stdout"
  local stderr="$TMP/${name}.stderr"
  if "$@" >"$stdout" 2>"$stderr"; then
    echo "expected command to fail: $name" >&2
    sed -n '1,160p' "$stdout" >&2
    sed -n '1,160p' "$stderr" >&2
    exit 1
  fi
  cat "$stdout" "$stderr" >"$TMP/${name}.combined"
  assert_has "$TMP/${name}.combined" "$pattern"
}

write_repo_config() {
  local root=$1
  mkdir -p "$root/.issue-lane"
  cat >"$root/.issue-lane/repo.json" <<'JSON'
{
  "startGates": {
    "requireLabels": ["status:ready"]
  }
}
JSON
}

write_drafts() {
  local file=$1
  cat >"$file" <<'JSON'
[
  {
    "title": "Add queue health summary",
    "summary": "Show ready, blocked, and in-progress lane counts.",
    "evidence": "Operators currently run separate issue-status and issue-doctor checks.",
    "expected": "A later lane can implement one summary view without hidden chat context.",
    "acceptance": [
      "Summary includes ready, blocked, and in-progress counts.",
      "Summary identifies the source command for each count."
    ],
    "dependencies": "None."
  },
  {
    "title": "Add drilldown links",
    "summary": "List issue references for each queue bucket.",
    "evidence": "Queue counts alone are not enough to choose the next lane.",
    "expected": "A later lane can navigate from each bucket to concrete issues.",
    "acceptance": [
      "Each bucket renders issue numbers and sanitized titles.",
      "Empty buckets render a stable empty state."
    ],
    "dependencies": "Depends on Add queue health summary exposing bucket data."
  }
]
JSON
}

run_writer() {
  local root=$1
  local drafts=$2
  shift 2
  node "$WRITER" \
    --root "$root" \
    --repo example/repo \
    --created 2026-06-17T12:34:56Z \
    --feature-title "Issue intelligence dashboard" \
    --context "Operators need one place to inspect issue lane health before starting work." \
    --default-priority P2 \
    --track workflow \
    --drafts-json "$drafts" \
    "$@"
}

HAPPY_ROOT="$TMP/happy/repo"
mkdir -p "$HAPPY_ROOT"
git -C "$HAPPY_ROOT" init -q
write_repo_config "$HAPPY_ROOT"
write_drafts "$TMP/drafts.json"
run_writer "$HAPPY_ROOT" "$TMP/drafts.json" >"$TMP/happy.out"
assert_has "$TMP/happy.out" "feature-breakdown: wrote .context/feature-breakdowns/20260617-123456-issue-intelligence-dashboard.md"

HAPPY_FILE="$HAPPY_ROOT/.context/feature-breakdowns/20260617-123456-issue-intelligence-dashboard.md"
test -f "$HAPPY_FILE" || { echo "missing output file: $HAPPY_FILE" >&2; exit 1; }
node -e '
const fs = require("node:fs")
const mode = fs.statSync(process.argv[1]).mode & 0o777
if (mode !== 0o600) {
  console.error(`expected mode 0600, got ${mode.toString(8)}`)
  process.exit(1)
}
' "$HAPPY_FILE"
assert_has "$HAPPY_FILE" "schema: issue-lanes/feature-breakdown/v1"
assert_has "$HAPPY_FILE" "status: draft"
assert_has "$HAPPY_FILE" "repo: example/repo"
test "$(grep -Fc -- "- Creation status: pending" "$HAPPY_FILE")" -eq 2 || {
  echo "expected both drafts to be pending" >&2
  sed -n '1,240p' "$HAPPY_FILE" >&2
  exit 1
}
assert_has "$HAPPY_FILE" "- Suggested labels: status:ready, priority:P2, track:workflow"

TRIAGED_ROOT="$TMP/triaged/repo"
mkdir -p "$TRIAGED_ROOT/.issue-lane"
cat >"$TRIAGED_ROOT/.issue-lane/repo.json" <<'JSON'
{
  "startGates": {
    "requireLabels": ["status:triaged"]
  }
}
JSON
write_drafts "$TMP/triaged-drafts.json"
run_writer "$TRIAGED_ROOT" "$TMP/triaged-drafts.json" >"$TMP/triaged.out"
TRIAGED_FILE="$TRIAGED_ROOT/.context/feature-breakdowns/20260617-123456-issue-intelligence-dashboard.md"
assert_has "$TRIAGED_FILE" "- Suggested labels: status:triaged, priority:P2, track:workflow"
assert_not_has "$TRIAGED_FILE" "status:ready"

NO_PRIORITY_ROOT="$TMP/no-priority/repo"
mkdir -p "$NO_PRIORITY_ROOT/.issue-lane"
cat >"$NO_PRIORITY_ROOT/.issue-lane/repo.json" <<'JSON'
{
  "startGates": {
    "requireLabels": ["status:ready"],
    "requirePriorityLabel": false
  }
}
JSON
write_drafts "$TMP/no-priority-drafts.json"
run_writer "$NO_PRIORITY_ROOT" "$TMP/no-priority-drafts.json" >"$TMP/no-priority.out"
NO_PRIORITY_FILE="$NO_PRIORITY_ROOT/.context/feature-breakdowns/20260617-123456-issue-intelligence-dashboard.md"
assert_has "$NO_PRIORITY_FILE" "- Suggested labels: status:ready, track:workflow"
assert_not_has "$NO_PRIORITY_FILE" "priority:P2"

node -e '
const fs = require("node:fs")
const base = JSON.parse(fs.readFileSync(process.argv[1], "utf8"))
const eight = Array.from({ length: 8 }, (_, i) => ({ ...base[0], title: `Draft ${i + 1}` }))
fs.writeFileSync(process.argv[2], JSON.stringify(eight))
' "$TMP/drafts.json" "$TMP/eight.json"
mkdir -p "$TMP/eight/repo"
write_repo_config "$TMP/eight/repo"
assert_command_fails_with "eight-drafts" "feature-breakdown: expected 2 to 7 draft issues" \
  run_writer "$TMP/eight/repo" "$TMP/eight.json"

node -e '
const fs = require("node:fs")
const drafts = JSON.parse(fs.readFileSync(process.argv[1], "utf8"))
drafts[0].acceptance = ["Only one item."]
fs.writeFileSync(process.argv[2], JSON.stringify(drafts))
' "$TMP/drafts.json" "$TMP/one-acceptance.json"
mkdir -p "$TMP/one-acceptance/repo"
write_repo_config "$TMP/one-acceptance/repo"
assert_command_fails_with "one-acceptance" "feature-breakdown: draft 1 acceptance must contain 2 to 4 items" \
  run_writer "$TMP/one-acceptance/repo" "$TMP/one-acceptance.json"

node -e '
const fs = require("node:fs")
const drafts = JSON.parse(fs.readFileSync(process.argv[1], "utf8"))
delete drafts[0].title
fs.writeFileSync(process.argv[2], JSON.stringify(drafts))
' "$TMP/drafts.json" "$TMP/missing-title.json"
mkdir -p "$TMP/missing-title/repo"
write_repo_config "$TMP/missing-title/repo"
assert_command_fails_with "missing-title" "feature-breakdown: draft 1 title is required" \
  run_writer "$TMP/missing-title/repo" "$TMP/missing-title.json"

node -e '
const fs = require("node:fs")
const drafts = JSON.parse(fs.readFileSync(process.argv[1], "utf8"))
delete drafts[0].summary
fs.writeFileSync(process.argv[2], JSON.stringify(drafts))
' "$TMP/drafts.json" "$TMP/missing-summary.json"
mkdir -p "$TMP/missing-summary/repo"
write_repo_config "$TMP/missing-summary/repo"
assert_command_fails_with "missing-summary" "feature-breakdown: draft 1 summary is required" \
  run_writer "$TMP/missing-summary/repo" "$TMP/missing-summary.json"

node -e '
const fs = require("node:fs")
const drafts = JSON.parse(fs.readFileSync(process.argv[1], "utf8"))
delete drafts[0].evidence
fs.writeFileSync(process.argv[2], JSON.stringify(drafts))
' "$TMP/drafts.json" "$TMP/missing-evidence.json"
mkdir -p "$TMP/missing-evidence/repo"
write_repo_config "$TMP/missing-evidence/repo"
assert_command_fails_with "missing-evidence" "feature-breakdown: draft 1 evidence is required" \
  run_writer "$TMP/missing-evidence/repo" "$TMP/missing-evidence.json"

node -e '
const fs = require("node:fs")
const drafts = JSON.parse(fs.readFileSync(process.argv[1], "utf8"))
delete drafts[0].expected
fs.writeFileSync(process.argv[2], JSON.stringify(drafts))
' "$TMP/drafts.json" "$TMP/missing-expected.json"
mkdir -p "$TMP/missing-expected/repo"
write_repo_config "$TMP/missing-expected/repo"
assert_command_fails_with "missing-expected" "feature-breakdown: draft 1 expected is required" \
  run_writer "$TMP/missing-expected/repo" "$TMP/missing-expected.json"

node -e '
const fs = require("node:fs")
const drafts = JSON.parse(fs.readFileSync(process.argv[1], "utf8"))
delete drafts[0].dependencies
fs.writeFileSync(process.argv[2], JSON.stringify(drafts))
' "$TMP/drafts.json" "$TMP/missing-dependencies.json"
mkdir -p "$TMP/missing-dependencies/repo"
write_repo_config "$TMP/missing-dependencies/repo"
assert_command_fails_with "missing-dependencies" "feature-breakdown: draft 1 dependencies is required" \
  run_writer "$TMP/missing-dependencies/repo" "$TMP/missing-dependencies.json"

REQUIRED_ROOT="$TMP/required/repo"
mkdir -p "$REQUIRED_ROOT"
write_repo_config "$REQUIRED_ROOT"
assert_command_fails_with "missing-repo" "feature-breakdown: --repo is required" \
  node "$WRITER" \
    --root "$REQUIRED_ROOT" \
    --created 2026-06-17T12:34:56Z \
    --feature-title "Issue intelligence dashboard" \
    --context "Operators need one place to inspect issue lane health before starting work." \
    --default-priority P2 \
    --track workflow \
    --drafts-json "$TMP/drafts.json"

assert_command_fails_with "missing-feature-title" "feature-breakdown: --feature-title is required" \
  node "$WRITER" \
    --root "$REQUIRED_ROOT" \
    --repo example/repo \
    --created 2026-06-17T12:34:56Z \
    --context "Operators need one place to inspect issue lane health before starting work." \
    --default-priority P2 \
    --track workflow \
    --drafts-json "$TMP/drafts.json"

assert_command_fails_with "missing-context" "feature-breakdown: --context is required" \
  node "$WRITER" \
    --root "$REQUIRED_ROOT" \
    --repo example/repo \
    --created 2026-06-17T12:34:56Z \
    --feature-title "Issue intelligence dashboard" \
    --default-priority P2 \
    --track workflow \
    --drafts-json "$TMP/drafts.json"

assert_command_fails_with "missing-drafts-json" "feature-breakdown: --drafts-json is required" \
  node "$WRITER" \
    --root "$REQUIRED_ROOT" \
    --repo example/repo \
    --created 2026-06-17T12:34:56Z \
    --feature-title "Issue intelligence dashboard" \
    --context "Operators need one place to inspect issue lane health before starting work." \
    --default-priority P2 \
    --track workflow

UNSAFE_CONTEXT_ROOT="$TMP/unsafe-context/repo"
UNSAFE_CONTEXT_OUTSIDE="$TMP/unsafe-context/outside"
mkdir -p "$UNSAFE_CONTEXT_ROOT" "$UNSAFE_CONTEXT_OUTSIDE"
write_repo_config "$UNSAFE_CONTEXT_ROOT"
ln -s "$UNSAFE_CONTEXT_OUTSIDE" "$UNSAFE_CONTEXT_ROOT/.context"
assert_command_fails_with "unsafe-context" "feature-breakdown: refusing unsafe .context path" \
  run_writer "$UNSAFE_CONTEXT_ROOT" "$TMP/drafts.json"

UNSAFE_BREAKDOWNS_ROOT="$TMP/unsafe-breakdowns/repo"
UNSAFE_BREAKDOWNS_OUTSIDE="$TMP/unsafe-breakdowns/outside"
mkdir -p "$UNSAFE_BREAKDOWNS_ROOT/.context" "$UNSAFE_BREAKDOWNS_OUTSIDE"
write_repo_config "$UNSAFE_BREAKDOWNS_ROOT"
ln -s "$UNSAFE_BREAKDOWNS_OUTSIDE" "$UNSAFE_BREAKDOWNS_ROOT/.context/feature-breakdowns"
assert_command_fails_with "unsafe-breakdowns" "feature-breakdown: refusing unsafe .context path" \
  run_writer "$UNSAFE_BREAKDOWNS_ROOT" "$TMP/drafts.json"
test ! -e "$UNSAFE_BREAKDOWNS_OUTSIDE/20260617-123456-issue-intelligence-dashboard.md" || {
  echo "unsafe feature-breakdowns symlink wrote outside repo" >&2
  exit 1
}

DRAFTS_DIR_ROOT="$TMP/drafts-dir/repo"
mkdir -p "$DRAFTS_DIR_ROOT"
write_repo_config "$DRAFTS_DIR_ROOT"
assert_command_fails_with "drafts-json-directory" "feature-breakdown: --drafts-json must be a regular file" \
  run_writer "$DRAFTS_DIR_ROOT" "$TMP"

BIG_DRAFTS_ROOT="$TMP/big-drafts/repo"
mkdir -p "$BIG_DRAFTS_ROOT"
write_repo_config "$BIG_DRAFTS_ROOT"
node -e 'require("node:fs").writeFileSync(process.argv[1], " ".repeat(256 * 1024 + 1))' "$TMP/big-drafts.json"
assert_command_fails_with "drafts-json-too-large" "feature-breakdown: --drafts-json exceeds 262144 bytes" \
  run_writer "$BIG_DRAFTS_ROOT" "$TMP/big-drafts.json"

BAD_REPO_ROOT="$TMP/bad-repo/repo"
mkdir -p "$BAD_REPO_ROOT"
write_repo_config "$BAD_REPO_ROOT"
assert_command_fails_with "bad-repo" "feature-breakdown: --repo must be owner/repo" \
  run_writer "$BAD_REPO_ROOT" "$TMP/drafts.json" --repo "foo: bar"

LABEL_OBJECT_ROOT="$TMP/label-object/repo"
mkdir -p "$LABEL_OBJECT_ROOT"
write_repo_config "$LABEL_OBJECT_ROOT"
node -e '
const fs = require("node:fs")
const drafts = JSON.parse(fs.readFileSync(process.argv[1], "utf8"))
drafts[0].labels = [{ name: "status:ready" }]
fs.writeFileSync(process.argv[2], JSON.stringify(drafts))
' "$TMP/drafts.json" "$TMP/label-object.json"
assert_command_fails_with "label-object" "feature-breakdown: draft 1 label 1 must be a non-empty string" \
  run_writer "$LABEL_OBJECT_ROOT" "$TMP/label-object.json"

LABEL_COMMA_ROOT="$TMP/label-comma/repo"
mkdir -p "$LABEL_COMMA_ROOT"
write_repo_config "$LABEL_COMMA_ROOT"
node -e '
const fs = require("node:fs")
const drafts = JSON.parse(fs.readFileSync(process.argv[1], "utf8"))
drafts[0].labels = ["status:ready,priority:P1"]
fs.writeFileSync(process.argv[2], JSON.stringify(drafts))
' "$TMP/drafts.json" "$TMP/label-comma.json"
assert_command_fails_with "label-comma" "feature-breakdown: draft 1 label 1 must not contain commas, newlines, or control characters" \
  run_writer "$LABEL_COMMA_ROOT" "$TMP/label-comma.json"

assert_command_fails_with "overwrite" "feature-breakdown: refusing to overwrite existing draft" \
  run_writer "$HAPPY_ROOT" "$TMP/drafts.json"

BLOCK_LABEL_ROOT="$TMP/block-label/repo"
mkdir -p "$BLOCK_LABEL_ROOT"
write_repo_config "$BLOCK_LABEL_ROOT"
node -e '
const fs = require("node:fs")
const drafts = JSON.parse(fs.readFileSync(process.argv[1], "utf8"))
drafts[0].labels = ["agent:needs-human"]
fs.writeFileSync(process.argv[2], JSON.stringify(drafts))
' "$TMP/drafts.json" "$TMP/block-label.json"
assert_command_fails_with "block-label" 'feature-breakdown: draft 1 label "agent:needs-human" blocks start' \
  run_writer "$BLOCK_LABEL_ROOT" "$TMP/block-label.json"

TIMESTAMP_ROOT="$TMP/bad-timestamp/repo"
mkdir -p "$TIMESTAMP_ROOT"
write_repo_config "$TIMESTAMP_ROOT"
assert_command_fails_with "bad-timestamp" "feature-breakdown: --created must be a strict ISO UTC timestamp ending in Z" \
  run_writer "$TIMESTAMP_ROOT" "$TMP/drafts.json" --created 2026-06-17T12:34:56+00:00

BAD_OVERLAY_ROOT="$TMP/bad-overlay/repo"
mkdir -p "$BAD_OVERLAY_ROOT/.issue-lane"
printf '{ not json\n' >"$BAD_OVERLAY_ROOT/.issue-lane/repo.json"
assert_command_fails_with "bad-overlay" "feature-breakdown: invalid repo overlay" \
  run_writer "$BAD_OVERLAY_ROOT" "$TMP/drafts.json"

echo "feature-breakdown smoke: passed"
