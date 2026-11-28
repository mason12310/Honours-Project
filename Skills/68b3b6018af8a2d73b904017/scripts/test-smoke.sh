#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
REPORTER="$SCRIPT_DIR/report-standup.mjs"

bash -n "$SCRIPT_DIR/test-smoke.sh"

TMP="$(mktemp -d "${TMPDIR:-/tmp}/issue-standup-smoke.XXXXXX")"
cleanup() { rm -rf "$TMP"; }
trap cleanup EXIT

assert_has() {
  local file=$1
  local pattern=$2
  grep -Fq -- "$pattern" "$file" || {
    echo "missing pattern: $pattern" >&2
    sed -n '1,260p' "$file" >&2
    exit 1
  }
}

assert_not_has() {
  local file=$1
  local pattern=$2
  if grep -Fq -- "$pattern" "$file"; then
    echo "unexpected pattern: $pattern" >&2
    sed -n '1,260p' "$file" >&2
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
mkdir -p "$ROOT/.context"
cat >"$ROOT/.context/issue-14-lane-state.json" <<'JSON'
{
  "schema": "issue-lane/state/v2",
  "issue": 14,
  "phase": "executing"
}
JSON
cat >"$ROOT/.context/issue-15-lane-state.json" <<'JSON'
{
  "schema": "issue-lane/state/v2",
  "issue": 15,
  "phase": "reviewing"
}
JSON

OPEN_ISSUES='[
  {"number":12,"title":"Ready **now** <script>","labels":[{"name":"status:ready"},{"name":"priority:P1"},{"name":"track:ui"}],"updatedAt":"2026-06-17T11:00:00Z"},
  {"number":13,"title":"Needs human review","labels":[{"name":"status:ready"},{"name":"priority:P2"},{"name":"agent:needs-human"}],"updatedAt":"2026-06-17T10:00:00Z"},
  {"number":14,"title":"Local lane issue","labels":[{"name":"status:ready"},{"name":"priority:P3"},{"name":"track:ops"}],"updatedAt":"2026-06-10T10:00:00Z"},
  {"number":15,"title":"Open PR issue","labels":[{"name":"status:ready"},{"name":"priority:P2"},{"name":"track:core"}],"updatedAt":"2026-06-17T09:30:00Z"},
  {"number":16,"title":"Same track ready concern","labels":[{"name":"status:ready"},{"name":"priority:P2"},{"name":"track:core"}],"updatedAt":"2026-06-17T09:45:00Z"},
  {"number":17,"title":"Merged dev issue","labels":[{"name":"status:ready"},{"name":"status:merged-dev"},{"name":"priority:P2"}],"updatedAt":"2026-06-17T09:15:00Z"}
]'
CLOSED_ISSUES='[
  {"number":10,"title":"Close **linked** <script>","labels":[{"name":"status:ready"},{"name":"priority:P1"}],"closedAt":"2026-06-17T09:00:00Z","updatedAt":"2026-06-15T09:00:00Z"},
  {"number":99,"title":"Old closed issue with fresh update","labels":[{"name":"status:ready"},{"name":"priority:P3"}],"closedAt":"2026-06-15T09:00:00Z","updatedAt":"2026-06-17T09:00:00Z"}
]'
OPEN_PRS='[
  {"number":31,"title":"Implement open PR","closingIssuesReferences":[{"number":15}],"updatedAt":"2026-06-17T10:30:00Z"}
]'
MERGED_PRS='[
  {"number":30,"title":"Merge linked PR","closingIssuesReferences":[{"number":10}],"mergedAt":"2026-06-17T09:05:00Z","updatedAt":"2026-06-15T09:05:00Z"},
  {"number":32,"title":"Merge without structured link","closingIssuesReferences":[],"mergedAt":"2026-06-17T08:00:00Z","updatedAt":"2026-06-15T08:00:00Z"},
  {"number":100,"title":"Old merged PR with fresh update","closingIssuesReferences":[],"mergedAt":"2026-06-15T08:00:00Z","updatedAt":"2026-06-17T08:00:00Z"}
]'

OUT="$TMP/out.md"
ISSUE_STANDUP_FIXTURE=1 \
ISSUE_STANDUP_REPO='example/repo' \
ISSUE_STANDUP_OPEN_ISSUES_JSON="$OPEN_ISSUES" \
ISSUE_STANDUP_CLOSED_ISSUES_JSON="$CLOSED_ISSUES" \
ISSUE_STANDUP_OPEN_PRS_JSON="$OPEN_PRS" \
ISSUE_STANDUP_MERGED_PRS_JSON="$MERGED_PRS" \
node "$REPORTER" --root "$ROOT" --now 2026-06-17T12:00:00Z >"$OUT"

assert_has "$OUT" '# Issue standup — example/repo — 2026-06-17'
assert_has "$OUT" '## Window'
assert_has "$OUT" '## Completed or merged'
assert_has "$OUT" '## In progress'
assert_has "$OUT" '## Newly ready'
assert_has "$OUT" '## Blocked or needs human'
assert_has "$OUT" '## Unlinked recent activity'
assert_has "$OUT" '## Suggested next action'
assert_has "$OUT" '2026-06-16T12:00:00.000Z → 2026-06-17T12:00:00.000Z'

section "$OUT" 'Completed or merged' >"$TMP/completed.md"
assert_has "$TMP/completed.md" '**#10** · `Close **linked** <script>` — closed 2026-06-17T09:00:00.000Z; merged PR #30 2026-06-17T09:05:00.000Z'
if [[ "$(grep -Fc '#10' "$TMP/completed.md")" != "1" ]]; then
  echo "expected linked issue and merged PR to render once" >&2
  sed -n '1,160p' "$TMP/completed.md" >&2
  exit 1
fi
assert_not_has "$TMP/completed.md" 'Old closed issue'
assert_not_has "$TMP/completed.md" 'Old merged PR'
assert_not_has "$OUT" 'Old closed issue with fresh update'
assert_not_has "$OUT" 'Old merged PR with fresh update'

section "$OUT" 'Unlinked recent activity' >"$TMP/unlinked.md"
assert_has "$TMP/unlinked.md" 'PR #32 · `Merge without structured link` — merged 2026-06-17T08:00:00.000Z'
assert_not_has "$TMP/unlinked.md" 'Old merged PR'

section "$OUT" 'In progress' >"$TMP/in-progress.md"
assert_has "$TMP/in-progress.md" '**#15** · `Open PR issue` — open PR #31 · labels: `status:ready`, `priority:P2`, `track:core`'
assert_has "$TMP/in-progress.md" '**#14** · local lane state `executing`'
if [[ "$(grep -Fc '#15' "$TMP/in-progress.md")" != "1" ]]; then
  echo "expected open PR to suppress duplicate local lane state for #15" >&2
  sed -n '1,160p' "$TMP/in-progress.md" >&2
  exit 1
fi

section "$OUT" 'Newly ready' >"$TMP/ready.md"
assert_has "$TMP/ready.md" '**#12** · `Ready **now** <script>` — updated 2026-06-17T11:00:00.000Z'
assert_not_has "$TMP/ready.md" '[run](https://evil.test)'

section "$OUT" 'Blocked or needs human' >"$TMP/blocked.md"
assert_has "$TMP/blocked.md" '**#13** · `Needs human review` — blocked label `agent:needs-human`'
assert_has "$TMP/blocked.md" '**#16** · `Same track ready concern` — same-track in-flight concern on `track:core`'
assert_has "$TMP/blocked.md" '**#17** · `Merged dev issue` — blocked label `status:merged-dev`'

assert_command_fails_with "missing-open-issues" 'ISSUE_STANDUP_OPEN_ISSUES_JSON' \
  env -u ISSUE_STANDUP_REPO -u ISSUE_STANDUP_OPEN_ISSUES_JSON -u ISSUE_STANDUP_CLOSED_ISSUES_JSON -u ISSUE_STANDUP_OPEN_PRS_JSON -u ISSUE_STANDUP_MERGED_PRS_JSON \
    ISSUE_STANDUP_FIXTURE=1 \
    ISSUE_STANDUP_REPO='example/repo' \
    ISSUE_STANDUP_CLOSED_ISSUES_JSON="$CLOSED_ISSUES" \
    ISSUE_STANDUP_OPEN_PRS_JSON="$OPEN_PRS" \
    ISSUE_STANDUP_MERGED_PRS_JSON="$MERGED_PRS" \
    node "$REPORTER" --root "$ROOT" --now 2026-06-17T12:00:00Z

assert_command_fails_with "missing-repo" 'ISSUE_STANDUP_REPO' \
  env -u ISSUE_STANDUP_REPO -u ISSUE_STANDUP_OPEN_ISSUES_JSON -u ISSUE_STANDUP_CLOSED_ISSUES_JSON -u ISSUE_STANDUP_OPEN_PRS_JSON -u ISSUE_STANDUP_MERGED_PRS_JSON \
    ISSUE_STANDUP_FIXTURE=1 \
    ISSUE_STANDUP_OPEN_ISSUES_JSON="$OPEN_ISSUES" \
    ISSUE_STANDUP_CLOSED_ISSUES_JSON="$CLOSED_ISSUES" \
    ISSUE_STANDUP_OPEN_PRS_JSON="$OPEN_PRS" \
    ISSUE_STANDUP_MERGED_PRS_JSON="$MERGED_PRS" \
    node "$REPORTER" --root "$ROOT" --now 2026-06-17T12:00:00Z

assert_command_fails_with "missing-closed-issues" 'ISSUE_STANDUP_CLOSED_ISSUES_JSON' \
  env -u ISSUE_STANDUP_REPO -u ISSUE_STANDUP_OPEN_ISSUES_JSON -u ISSUE_STANDUP_CLOSED_ISSUES_JSON -u ISSUE_STANDUP_OPEN_PRS_JSON -u ISSUE_STANDUP_MERGED_PRS_JSON \
    ISSUE_STANDUP_FIXTURE=1 \
    ISSUE_STANDUP_REPO='example/repo' \
    ISSUE_STANDUP_OPEN_ISSUES_JSON="$OPEN_ISSUES" \
    ISSUE_STANDUP_OPEN_PRS_JSON="$OPEN_PRS" \
    ISSUE_STANDUP_MERGED_PRS_JSON="$MERGED_PRS" \
    node "$REPORTER" --root "$ROOT" --now 2026-06-17T12:00:00Z

assert_command_fails_with "missing-open-prs" 'ISSUE_STANDUP_OPEN_PRS_JSON' \
  env -u ISSUE_STANDUP_REPO -u ISSUE_STANDUP_OPEN_ISSUES_JSON -u ISSUE_STANDUP_CLOSED_ISSUES_JSON -u ISSUE_STANDUP_OPEN_PRS_JSON -u ISSUE_STANDUP_MERGED_PRS_JSON \
    ISSUE_STANDUP_FIXTURE=1 \
    ISSUE_STANDUP_REPO='example/repo' \
    ISSUE_STANDUP_OPEN_ISSUES_JSON="$OPEN_ISSUES" \
    ISSUE_STANDUP_CLOSED_ISSUES_JSON="$CLOSED_ISSUES" \
    ISSUE_STANDUP_MERGED_PRS_JSON="$MERGED_PRS" \
    node "$REPORTER" --root "$ROOT" --now 2026-06-17T12:00:00Z

assert_command_fails_with "missing-merged-prs" 'ISSUE_STANDUP_MERGED_PRS_JSON' \
  env -u ISSUE_STANDUP_REPO -u ISSUE_STANDUP_OPEN_ISSUES_JSON -u ISSUE_STANDUP_CLOSED_ISSUES_JSON -u ISSUE_STANDUP_OPEN_PRS_JSON -u ISSUE_STANDUP_MERGED_PRS_JSON \
    ISSUE_STANDUP_FIXTURE=1 \
    ISSUE_STANDUP_REPO='example/repo' \
    ISSUE_STANDUP_OPEN_ISSUES_JSON="$OPEN_ISSUES" \
    ISSUE_STANDUP_CLOSED_ISSUES_JSON="$CLOSED_ISSUES" \
    ISSUE_STANDUP_OPEN_PRS_JSON="$OPEN_PRS" \
    node "$REPORTER" --root "$ROOT" --now 2026-06-17T12:00:00Z

assert_command_fails_with "loose-now-date" '--now must be an ISO timestamp' \
  env ISSUE_STANDUP_FIXTURE=1 \
    ISSUE_STANDUP_REPO='example/repo' \
    ISSUE_STANDUP_OPEN_ISSUES_JSON="$OPEN_ISSUES" \
    ISSUE_STANDUP_CLOSED_ISSUES_JSON="$CLOSED_ISSUES" \
    ISSUE_STANDUP_OPEN_PRS_JSON="$OPEN_PRS" \
    ISSUE_STANDUP_MERGED_PRS_JSON="$MERGED_PRS" \
    node "$REPORTER" --root "$ROOT" --now 'June 16, 2026'

assert_command_fails_with "rollover-since-date" '--since must be an ISO timestamp' \
  env ISSUE_STANDUP_FIXTURE=1 \
    ISSUE_STANDUP_REPO='example/repo' \
    ISSUE_STANDUP_OPEN_ISSUES_JSON="$OPEN_ISSUES" \
    ISSUE_STANDUP_CLOSED_ISSUES_JSON="$CLOSED_ISSUES" \
    ISSUE_STANDUP_OPEN_PRS_JSON="$OPEN_PRS" \
    ISSUE_STANDUP_MERGED_PRS_JSON="$MERGED_PRS" \
    node "$REPORTER" --root "$ROOT" --since 2026-02-30T00:00:00Z --now 2026-06-17T12:00:00Z

INTEGRATION_ROOT="$TMP/integration-root"
INTEGRATION_SUBDIR="$INTEGRATION_ROOT/nested/child"
FAKEBIN="$TMP/fakebin"
GH_LOG="$TMP/gh.log"
git -C "$TMP" init -q integration-root
mkdir -p "$INTEGRATION_SUBDIR" "$FAKEBIN"
cat >"$FAKEBIN/gh" <<'SH'
#!/usr/bin/env bash
set -euo pipefail
printf '%s|%s\n' "$(pwd -P)" "$*" >>"$GH_LOG"
if [[ "$1 $2" == "repo view" ]]; then
  printf '{"nameWithOwner":"example/repo"}\n'
elif [[ "$*" == issue\ list*--state\ open* ]]; then
  printf '[]\n'
elif [[ "$*" == issue\ list*--state\ closed* ]]; then
  printf '[]\n'
elif [[ "$*" == pr\ list*--state\ open* ]]; then
  printf '[]\n'
elif [[ "$*" == pr\ list*--state\ merged* ]]; then
  printf '[]\n'
else
  echo "unexpected gh invocation: $*" >&2
  exit 2
fi
SH
chmod +x "$FAKEBIN/gh"

env -u ISSUE_STANDUP_FIXTURE -u ISSUE_STANDUP_REPO -u ISSUE_STANDUP_OPEN_ISSUES_JSON -u ISSUE_STANDUP_CLOSED_ISSUES_JSON -u ISSUE_STANDUP_OPEN_PRS_JSON -u ISSUE_STANDUP_MERGED_PRS_JSON \
  GH_LOG="$GH_LOG" \
  PATH="$FAKEBIN:$PATH" \
  node "$REPORTER" --root "$INTEGRATION_SUBDIR" --limit 3 --now 2026-06-17T12:00:00Z >"$TMP/integration.md"

EXPECTED_INTEGRATION_ROOT="$(git -C "$INTEGRATION_SUBDIR" rev-parse --show-toplevel)"
if [[ "$(wc -l <"$GH_LOG" | tr -d ' ')" != "5" ]]; then
  echo "expected fake gh to be called 5 times" >&2
  sed -n '1,120p' "$GH_LOG" >&2
  exit 1
fi
while IFS='|' read -r cwd args; do
  if [[ "$cwd" != "$EXPECTED_INTEGRATION_ROOT" ]]; then
    echo "expected fake gh cwd $EXPECTED_INTEGRATION_ROOT, got $cwd" >&2
    exit 1
  fi
done <"$GH_LOG"

OPEN_ISSUES_CALL="$(grep -F '|issue list ' "$GH_LOG" | grep -F -- '--state open')"
CLOSED_ISSUES_CALL="$(grep -F '|issue list ' "$GH_LOG" | grep -F -- '--state closed')"
OPEN_PRS_CALL="$(grep -F '|pr list ' "$GH_LOG" | grep -F -- '--state open')"
MERGED_PRS_CALL="$(grep -F '|pr list ' "$GH_LOG" | grep -F -- '--state merged')"

assert_has "$GH_LOG" '|repo view --json nameWithOwner'
if [[ "$OPEN_ISSUES_CALL" != "$EXPECTED_INTEGRATION_ROOT|issue list --repo example/repo --state open --json number,title,labels,updatedAt --limit 4" ]]; then
  echo "open issues call mismatch: $OPEN_ISSUES_CALL" >&2
  exit 1
fi
if [[ "$CLOSED_ISSUES_CALL" != "$EXPECTED_INTEGRATION_ROOT|issue list --repo example/repo --state closed --search closed:>=2026-06-16 --json number,title,labels,closedAt,updatedAt --limit 4" ]]; then
  echo "closed issues call mismatch: $CLOSED_ISSUES_CALL" >&2
  exit 1
fi
if [[ "$OPEN_PRS_CALL" != "$EXPECTED_INTEGRATION_ROOT|pr list --repo example/repo --state open --json number,title,closingIssuesReferences,updatedAt --limit 4" ]]; then
  echo "open PRs call mismatch: $OPEN_PRS_CALL" >&2
  exit 1
fi
if [[ "$MERGED_PRS_CALL" != "$EXPECTED_INTEGRATION_ROOT|pr list --repo example/repo --state merged --search merged:>=2026-06-16 --json number,title,closingIssuesReferences,mergedAt,updatedAt --limit 4" ]]; then
  echo "merged PRs call mismatch: $MERGED_PRS_CALL" >&2
  exit 1
fi
