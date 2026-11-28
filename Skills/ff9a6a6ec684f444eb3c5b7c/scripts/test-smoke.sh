#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
REPORTER="$SCRIPT_DIR/report-status.mjs"

bash -n "$SCRIPT_DIR/test-smoke.sh"

TMP="$(mktemp -d "${TMPDIR:-/tmp}/issue-status-smoke.XXXXXX")"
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

section() {
  local file=$1
  local heading=$2
  awk -v heading="## ${heading}" '
    $0 == heading { flag = 1; next }
    /^## / { flag = 0 }
    flag { print }
  ' "$file"
}

ROOT="$TMP/repo"
mkdir -p "$ROOT/.context" "$ROOT/.issue-lane"

cat >"$ROOT/.issue-lane/repo.json" <<'JSON'
{
  "tracks": [
    { "name": "core" }
  ]
}
JSON

cat >"$ROOT/.context/issue-4-lane-state.json" <<'JSON'
{
  "schema": "issue-lane/state/v2",
  "issue": 4,
  "phase": "executing"
}
JSON
printf '{ not json\n' >"$ROOT/.context/issue-6-lane-state.json"

ISSUES='[
  {"number":1,"title":"Ready search target","labels":[{"name":"status:ready"},{"name":"priority:P0"},{"name":"track:core"}],"updatedAt":"2026-06-04T10:00:00Z"},
  {"number":2,"title":"Blocked <script>","labels":[{"name":"status:ready"},{"name":"priority:P1"},{"name":"agent:needs-human"},{"name":"track:core"}],"updatedAt":"2026-06-04T11:00:00Z"},
  {"number":3,"title":"Missing ready","labels":[{"name":"priority:P2"},{"name":"track:unknown"},{"name":"track:bad-"}],"updatedAt":"2026-06-04T12:00:00Z"},
  {"number":4,"title":"Local WIP issue","labels":[{"name":"status:ready"},{"name":"priority:P3"},{"name":"track:core"}],"updatedAt":"2026-06-04T13:00:00Z"},
  {"number":5,"title":"PR in flight","labels":[{"name":"status:ready"},{"name":"priority:P2"},{"name":"track:core"}],"updatedAt":"2026-06-04T14:00:00Z"}
]'
PRS='[
  {"number":9,"title":"Implement issue 5","closingIssuesReferences":[{"number":5}]}
]'

OUT="$TMP/out.md"
ISSUE_STATUS_FIXTURE=1 \
ISSUE_STATUS_REPO='example/repo' \
ISSUE_STATUS_ISSUES_JSON="$ISSUES" \
ISSUE_STATUS_PRS_JSON="$PRS" \
node "$REPORTER" --root "$ROOT" --now 2026-06-17T09:00:00Z >"$OUT" 2>"$TMP/out.stderr"

assert_has "$OUT" '# Issue status — example/repo — 2026-06-17'
assert_has "$OUT" '| Lane-ready | 1 |'
assert_has "$OUT" '| Not-ready | 1 |'
assert_has "$OUT" '| Blocked | 1 |'
assert_has "$OUT" '| Local WIP | 1 |'
assert_has "$OUT" '| In flight PR | 1 |'
assert_has "$OUT" '| priority:P0 | 1 |'
assert_has "$OUT" '| priority:P1 | 1 |'
assert_has "$OUT" '| priority:P2 | 2 |'
assert_has "$OUT" '| priority:P3 | 1 |'
assert_has "$OUT" '## Track summary'
assert_has "$OUT" '| core | 1 | 0 | 1 | 1 | 1 |'
assert_has "$OUT" '| unknown | 0 | 1 | 0 | 0 | 0 |'
assert_has "$OUT" '## Warnings'
assert_has "$OUT" 'Issue \#3 uses undeclared track'
assert_has "$OUT" 'Issue \#3 has malformed track label'
assert_has "$OUT" 'Issue \#3 is not lane-ready'
assert_has "$OUT" 'skipping malformed lane state'
assert_has "$OUT" '## Bucket details'
assert_has "$OUT" '| #1 | `Ready search target` | lane-ready | lane-ready | `status:ready`, `priority:P0`, `track:core` |  |  |'
assert_has "$OUT" '1. **#1** · `Ready search target`'
assert_has "$OUT" '- **#2** · `Blocked <script>` — blocked label `agent:needs-human`'
assert_has "$OUT" '- **#3** · `Missing ready` — missing label `status:ready`'
assert_has "$OUT" '- **#4** · `Local WIP issue` — phase `executing` · labels: `status:ready`, `priority:P3`, `track:core`'
assert_has "$OUT" '- **#5** · `PR in flight` — PR #9 · labels: `status:ready`, `priority:P2`, `track:core`'

BLOCKED="$TMP/blocked.md"
ISSUE_STATUS_FIXTURE=1 \
ISSUE_STATUS_REPO='example/repo' \
ISSUE_STATUS_ISSUES_JSON="$ISSUES" \
ISSUE_STATUS_PRS_JSON="$PRS" \
node "$REPORTER" --root "$ROOT" --filter blocked --now 2026-06-17T09:00:00Z >"$BLOCKED" 2>"$TMP/blocked.stderr"
section "$BLOCKED" 'Blocked' >"$TMP/blocked-section.md"
assert_has "$TMP/blocked-section.md" '#2'
assert_not_has "$TMP/blocked-section.md" '#1'

QUERY="$TMP/query.md"
ISSUE_STATUS_FIXTURE=1 \
ISSUE_STATUS_REPO='example/repo' \
ISSUE_STATUS_ISSUES_JSON="$ISSUES" \
ISSUE_STATUS_PRS_JSON="$PRS" \
node "$REPORTER" --root "$ROOT" --query 'search target' --now 2026-06-17T09:00:00Z >"$QUERY" 2>"$TMP/query.stderr"
section "$QUERY" 'Search results' >"$TMP/query-section.md"
assert_has "$TMP/query-section.md" '#1'
assert_not_has "$TMP/query-section.md" '#2'

LIMIT="$TMP/limit.md"
ISSUE_STATUS_FIXTURE=1 \
ISSUE_STATUS_REPO='example/repo' \
ISSUE_STATUS_ISSUES_JSON="$ISSUES" \
ISSUE_STATUS_PRS_JSON="$PRS" \
node "$REPORTER" --root "$ROOT" --limit 1 --now 2026-06-17T09:00:00Z >"$LIMIT" 2>"$TMP/limit.stderr"
assert_has "$LIMIT" 'Recommendation skipped: more open issues or PRs exist than `--limit` allows.'
assert_not_has "$LIMIT" '1. **#1**'

assert_command_fails_with "missing-repo" 'ISSUE_STATUS_REPO' \
  env -u ISSUE_STATUS_REPO -u ISSUE_STATUS_ISSUES_JSON -u ISSUE_STATUS_PRS_JSON \
    ISSUE_STATUS_FIXTURE=1 \
    ISSUE_STATUS_ISSUES_JSON="$ISSUES" \
    ISSUE_STATUS_PRS_JSON="$PRS" \
    node "$REPORTER" --root "$ROOT" --now 2026-06-17T09:00:00Z

assert_command_fails_with "missing-issues" 'ISSUE_STATUS_ISSUES_JSON' \
  env -u ISSUE_STATUS_REPO -u ISSUE_STATUS_ISSUES_JSON -u ISSUE_STATUS_PRS_JSON \
    ISSUE_STATUS_FIXTURE=1 \
    ISSUE_STATUS_REPO='example/repo' \
    ISSUE_STATUS_PRS_JSON="$PRS" \
    node "$REPORTER" --root "$ROOT" --now 2026-06-17T09:00:00Z

assert_command_fails_with "missing-prs" 'ISSUE_STATUS_PRS_JSON' \
  env -u ISSUE_STATUS_REPO -u ISSUE_STATUS_ISSUES_JSON -u ISSUE_STATUS_PRS_JSON \
    ISSUE_STATUS_FIXTURE=1 \
    ISSUE_STATUS_REPO='example/repo' \
    ISSUE_STATUS_ISSUES_JSON="$ISSUES" \
    node "$REPORTER" --root "$ROOT" --now 2026-06-17T09:00:00Z

assert_command_fails_with "loose-now" '--now must be an ISO timestamp' \
  env -u ISSUE_STATUS_REPO -u ISSUE_STATUS_ISSUES_JSON -u ISSUE_STATUS_PRS_JSON \
    ISSUE_STATUS_FIXTURE=1 \
    ISSUE_STATUS_REPO='example/repo' \
    ISSUE_STATUS_ISSUES_JSON="$ISSUES" \
    ISSUE_STATUS_PRS_JSON="$PRS" \
    node "$REPORTER" --root "$ROOT" --now 'June 16, 2026'

assert_command_fails_with "rollover-now" '--now must be an ISO timestamp' \
  env -u ISSUE_STATUS_REPO -u ISSUE_STATUS_ISSUES_JSON -u ISSUE_STATUS_PRS_JSON \
    ISSUE_STATUS_FIXTURE=1 \
    ISSUE_STATUS_REPO='example/repo' \
    ISSUE_STATUS_ISSUES_JSON="$ISSUES" \
    ISSUE_STATUS_PRS_JSON="$PRS" \
    node "$REPORTER" --root "$ROOT" --now 2026-02-30T00:00:00Z

GIT_ROOT="$TMP/git-root"
SUBDIR="$GIT_ROOT/nested/child"
git -C "$TMP" init -q git-root
mkdir -p "$SUBDIR"
EXPECTED_NON_FIXTURE_ROOT="$(git -C "$SUBDIR" rev-parse --show-toplevel)"
NON_FIXTURE_ROOT="$(
  ROOT="$SUBDIR" node --input-type=module - "$REPORTER" <<'NODE'
const { resolveExecutionRoot } = await import(process.argv[2])
const root = resolveExecutionRoot(process.env.ROOT, {})
process.stdout.write(root)
NODE
)"
if [[ "$NON_FIXTURE_ROOT" != "$EXPECTED_NON_FIXTURE_ROOT" ]]; then
  echo "expected non-fixture root $EXPECTED_NON_FIXTURE_ROOT, got $NON_FIXTURE_ROOT" >&2
  exit 1
fi

EXPECTED_FIXTURE_ROOT="$(ROOT="$SUBDIR" node -e 'process.stdout.write(require("node:path").resolve(process.env.ROOT))')"
FIXTURE_ROOT="$(
  ROOT="$SUBDIR" node --input-type=module - "$REPORTER" <<'NODE'
const { resolveExecutionRoot } = await import(process.argv[2])
const root = resolveExecutionRoot(process.env.ROOT, { ISSUE_STATUS_FIXTURE: '1' })
process.stdout.write(root)
NODE
)"
if [[ "$FIXTURE_ROOT" != "$EXPECTED_FIXTURE_ROOT" ]]; then
  echo "expected fixture root $EXPECTED_FIXTURE_ROOT, got $FIXTURE_ROOT" >&2
  exit 1
fi

INTEGRATION_ROOT="$TMP/integration-root"
INTEGRATION_SUBDIR="$INTEGRATION_ROOT/nested/child"
FAKEBIN="$TMP/fakebin"
GH_CWD_LOG="$TMP/gh-cwd.log"
GH_ARG_LOG="$TMP/gh-args.log"
git -C "$TMP" init -q integration-root
mkdir -p "$INTEGRATION_SUBDIR" "$INTEGRATION_ROOT/.context" "$INTEGRATION_ROOT/.issue-lane" "$FAKEBIN"
cat >"$INTEGRATION_ROOT/.context/issue-4-lane-state.json" <<'JSON'
{
  "schema": "issue-lane/state/v2",
  "issue": 4,
  "phase": "executing"
}
JSON
cat >"$INTEGRATION_ROOT/.issue-lane/repo.json" <<'JSON'
{
  "startGates": {
    "requireLabels": ["queued"],
    "requirePriorityLabel": false
  }
}
JSON
cat >"$FAKEBIN/gh" <<'SH'
#!/usr/bin/env bash
set -euo pipefail
pwd -P >>"$GH_CWD_LOG"
printf '%s\n' "$*" >>"$GH_ARG_LOG"
if [[ "$1 $2" == "repo view" ]]; then
  printf '{"nameWithOwner":"example/repo"}\n'
elif [[ "$1 $2" == "issue list" ]]; then
  cat <<'JSON'
[
  {"number":1,"title":"Queued from overlay","labels":[{"name":"queued"}],"updatedAt":"2026-06-04T10:00:00Z"},
  {"number":4,"title":"Queued local WIP","labels":[{"name":"queued"}],"updatedAt":"2026-06-04T11:00:00Z"}
]
JSON
elif [[ "$1 $2" == "pr list" ]]; then
  printf '[]\n'
else
  echo "unexpected gh invocation: $*" >&2
  exit 2
fi
SH
chmod +x "$FAKEBIN/gh"

INTEGRATION_OUT="$TMP/integration.md"
env -u ISSUE_STATUS_FIXTURE -u ISSUE_STATUS_REPO -u ISSUE_STATUS_ISSUES_JSON -u ISSUE_STATUS_PRS_JSON \
  GH_CWD_LOG="$GH_CWD_LOG" \
  GH_ARG_LOG="$GH_ARG_LOG" \
  PATH="$FAKEBIN:$PATH" \
  node "$REPORTER" --root "$INTEGRATION_SUBDIR" --limit 3 --now 2026-06-17T09:00:00Z >"$INTEGRATION_OUT"

assert_has "$INTEGRATION_OUT" '| Lane-ready | 1 |'
assert_has "$INTEGRATION_OUT" '| Local WIP | 1 |'
assert_has "$INTEGRATION_OUT" '| Not-ready | 0 |'
assert_has "$INTEGRATION_OUT" '1. **#1** · `Queued from overlay`'
assert_has "$INTEGRATION_OUT" '- **#4** · `Queued local WIP` — phase `executing` · labels: `queued`'

EXPECTED_INTEGRATION_ROOT="$(git -C "$INTEGRATION_SUBDIR" rev-parse --show-toplevel)"
if [[ "$(wc -l <"$GH_CWD_LOG" | tr -d ' ')" != "3" ]]; then
  echo "expected fake gh to be called 3 times" >&2
  sed -n '1,80p' "$GH_CWD_LOG" >&2
  exit 1
fi
while IFS= read -r cwd; do
  if [[ "$cwd" != "$EXPECTED_INTEGRATION_ROOT" ]]; then
    echo "expected fake gh cwd $EXPECTED_INTEGRATION_ROOT, got $cwd" >&2
    exit 1
  fi
done <"$GH_CWD_LOG"

cat >"$TMP/expected-gh-args.log" <<'EOF'
repo view --json nameWithOwner
issue list --repo example/repo --state open --json number,title,labels,updatedAt --limit 4
pr list --repo example/repo --state open --json number,title,closingIssuesReferences --limit 4
EOF
if ! diff -u "$TMP/expected-gh-args.log" "$GH_ARG_LOG"; then
  echo "fake gh args differed" >&2
  exit 1
fi
