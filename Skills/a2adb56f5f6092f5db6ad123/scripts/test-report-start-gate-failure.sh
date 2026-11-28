#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
SCRIPT="$HERE/report-start-gate-failure.mjs"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

cat >"$TMP/gh" <<'STUB'
#!/usr/bin/env bash
if [[ "$1" == "issue" && "$2" == "view" ]]; then
  cat "$GH_FIXTURE"
  exit 0
fi
exit 1
STUB
chmod +x "$TMP/gh"

run_report() {
  GH_CMD="$TMP/gh" GH_FIXTURE="$1" node "$SCRIPT" "${@:2}"
}

assert_has() {
  local file=$1
  local pattern=$2
  grep -Fq -- "$pattern" "$file" || {
    echo "missing pattern: $pattern" >&2
    sed -n '1,220p' "$file" >&2
    exit 1
  }
}

assert_command_fails_with() {
  local name=$1
  local pattern=$2
  shift 2
  local stdout="$TMP/${name}.stdout"
  local stderr="$TMP/${name}.stderr"
  if "$@" >"$stdout" 2>"$stderr"; then
    echo "expected command to fail: $name" >&2
    exit 1
  fi
  cat "$stdout" "$stderr" >"$TMP/${name}.combined"
  assert_has "$TMP/${name}.combined" "$pattern"
}

cat >"$TMP/human.json" <<'JSON'
{
  "number": 24,
  "title": "Needs human merge <script>",
  "state": "OPEN",
  "url": "https://example.test/issues/24",
  "body": "Tier C: human merge\n\nBlocked by #781, #782",
  "labels": [
    { "name": "status:ready" },
    { "name": "priority:P1" },
    { "name": "agent:needs-human" }
  ]
}
JSON
run_report "$TMP/human.json" 24 >"$TMP/human.md"
assert_has "$TMP/human.md" "# Start gate advisory - #24"
assert_has "$TMP/human.md" 'Issue: [#24](https://example.test/issues/24) - `Needs human merge <script>`'
assert_has "$TMP/human.md" "Result: blocked"
assert_has "$TMP/human.md" "- label \"agent:needs-human\" blocks start"
assert_has "$TMP/human.md" '- `agent:needs-human` requires human review before lane start.'
assert_has "$TMP/human.md" '- Body references blocker issue `#781`.'
assert_has "$TMP/human.md" '- Body references blocker issue `#782`.'
assert_has "$TMP/human.md" "No branch, worktree, label, issue, PR, or lane-state changes were made."

cat >"$TMP/merged.json" <<'JSON'
{
  "number": 25,
  "title": "Already merged",
  "state": "OPEN",
  "url": "https://example.test/issues/25",
  "body": "",
  "labels": [
    { "name": "status:ready" },
    { "name": "priority:P2" },
    { "name": "status:merged-dev" }
  ]
}
JSON
run_report "$TMP/merged.json" 25 >"$TMP/merged.md"
assert_has "$TMP/merged.md" "- label \"status:merged-dev\" blocks start"
assert_has "$TMP/merged.md" '- `status:merged-dev` suggests stale issue state after a dev merge.'

cat >"$TMP/notready.json" <<'JSON'
{
  "number": 26,
  "title": "Missing ready",
  "state": "OPEN",
  "url": "https://example.test/issues/26",
  "body": "",
  "labels": [
    { "name": "priority:P3" }
  ]
}
JSON
run_report "$TMP/notready.json" 26 >"$TMP/notready.md"
assert_has "$TMP/notready.md" "- missing required label \"status:ready\""
assert_has "$TMP/notready.md" "- Add required labels only after the issue is genuinely ready for a lane."

cat >"$TMP/multipri.json" <<'JSON'
{
  "number": 27,
  "title": "Bad priority",
  "state": "OPEN",
  "url": "https://example.test/issues/27",
  "body": "",
  "labels": [
    { "name": "status:ready" },
    { "name": "priority:P1" },
    { "name": "priority:P2" }
  ]
}
JSON
run_report "$TMP/multipri.json" 27 >"$TMP/multipri.md"
assert_has "$TMP/multipri.md" "- expected exactly one priority label priority:P0, priority:P1, priority:P2, or priority:P3; found 2"
assert_has "$TMP/multipri.md" '- Keep exactly one `priority:P0`-`priority:P3` label before starting a lane.'

cat >"$TMP/ready.json" <<'JSON'
{
  "number": 28,
  "title": "Ready",
  "state": "OPEN",
  "url": "https://example.test/issues/28",
  "body": "",
  "labels": [
    { "name": "status:ready" },
    { "name": "priority:P2" }
  ]
}
JSON
run_report "$TMP/ready.json" 28 >"$TMP/ready.md"
assert_has "$TMP/ready.md" "Result: passes"
assert_has "$TMP/ready.md" 'The issue currently passes start gates. Use `check-issue-ready.mjs 28` before starting implementation.'

assert_command_fails_with usage 'usage: report-start-gate-failure.mjs <issue-number>' \
  node "$SCRIPT"

echo "test-report-start-gate-failure: all cases passed"
