#!/usr/bin/env bash
# Smoke test for check-issue-ready.mjs using gh/git stubs.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
SCRIPT="$HERE/check-issue-ready.mjs"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

# Stub `gh`: emits the JSON in $GH_FIXTURE for `issue view`.
cat >"$TMP/gh" <<'STUB'
#!/usr/bin/env bash
if [[ "$1" == "issue" && "$2" == "view" ]]; then cat "$GH_FIXTURE"; exit 0; fi
exit 1
STUB
chmod +x "$TMP/gh"

run() { GH_CMD="$TMP/gh" GIT_CMD=/bin/true BRANCH_OVERRIDE="$1" GH_FIXTURE="$2" node "$SCRIPT" "${@:3}"; }

# Fixtures
ready() { printf '%s' '{"number":7,"state":"OPEN","labels":[{"name":"priority:P2"},{"name":"status:ready"}]}' >"$TMP/ready.json"; }
ready
# PASS: open, one priority label, status:ready, branch matches
run "feat/issue-7-thing" "$TMP/ready.json" 7 >/dev/null || { echo "FAIL: ready case should pass" >&2; exit 1; }

# FAIL: wrong branch
if run "feat/issue-9-thing" "$TMP/ready.json" 7 >/dev/null 2>&1; then echo "FAIL: wrong branch should fail" >&2; exit 1; fi

# PASS: skip branch check for pre-branch readiness gate
run "feat/unrelated" "$TMP/ready.json" 7 --skip-branch-check >/dev/null || {
  echo "FAIL: --skip-branch-check should skip branch validation" >&2
  exit 1
}

# FAIL: closed issue
printf '%s' '{"number":7,"state":"CLOSED","labels":[{"name":"priority:P2"},{"name":"status:ready"}]}' >"$TMP/closed.json"
if run "feat/issue-7-thing" "$TMP/closed.json" 7 >/dev/null 2>&1; then echo "FAIL: closed issue should fail" >&2; exit 1; fi

# FAIL: missing priority label
printf '%s' '{"number":7,"state":"OPEN","labels":[{"name":"status:ready"}]}' >"$TMP/nopri.json"
if run "feat/issue-7-thing" "$TMP/nopri.json" 7 >/dev/null 2>&1; then echo "FAIL: missing priority should fail" >&2; exit 1; fi

# FAIL: missing status:ready (without override)
printf '%s' '{"number":7,"state":"OPEN","labels":[{"name":"priority:P2"}]}' >"$TMP/notready.json"
if run "feat/issue-7-thing" "$TMP/notready.json" 7 >/dev/null 2>&1; then echo "FAIL: not-ready should fail" >&2; exit 1; fi
# PASS with --allow-unready
run "feat/issue-7-thing" "$TMP/notready.json" 7 --allow-unready >/dev/null || { echo "FAIL: --allow-unready should pass" >&2; exit 1; }

# FAIL: agent:needs-human blocks start (without override)
printf '%s' '{"number":7,"state":"OPEN","labels":[{"name":"priority:P2"},{"name":"status:ready"},{"name":"agent:needs-human"}]}' >"$TMP/human.json"
if run "feat/issue-7-thing" "$TMP/human.json" 7 >/dev/null 2>&1; then echo "FAIL: needs-human should fail" >&2; exit 1; fi
# PASS with --allow-human-required
run "feat/issue-7-thing" "$TMP/human.json" 7 --allow-human-required >/dev/null || { echo "FAIL: --allow-human-required should pass" >&2; exit 1; }

# FAIL: status:merged-dev blocks start even if status:ready is stale.
printf '%s' '{"number":7,"state":"OPEN","labels":[{"name":"priority:P2"},{"name":"status:ready"},{"name":"status:merged-dev"}]}' >"$TMP/merged-dev.json"
if run "feat/issue-7-thing" "$TMP/merged-dev.json" 7 >/dev/null 2>&1; then echo "FAIL: status:merged-dev should fail" >&2; exit 1; fi
# PASS with --allow-human-required because the override skips configured blocking labels.
run "feat/issue-7-thing" "$TMP/merged-dev.json" 7 --allow-human-required >/dev/null || { echo "FAIL: --allow-human-required should pass for status:merged-dev" >&2; exit 1; }

# PASS: repo overlay can replace the default required label.
OVERLAY_ROOT="$TMP/overlay-repo"
mkdir -p "$OVERLAY_ROOT/.issue-lane"
cat >"$OVERLAY_ROOT/.issue-lane/repo.json" <<'JSON'
{
  "startGates": {
    "requireLabels": ["queued"],
    "blockLabels": ["blocked"]
  }
}
JSON
printf '%s' '{"number":7,"state":"OPEN","labels":[{"name":"priority:P2"},{"name":"queued"}]}' >"$TMP/queued.json"
(cd "$OVERLAY_ROOT" && run "feat/issue-7-thing" "$TMP/queued.json" 7 >/dev/null) || {
  echo "FAIL: repo overlay should replace default required labels" >&2
  exit 1
}
printf '%s' '{"number":7,"state":"OPEN","labels":[{"name":"priority:P2"},{"name":"queued"},{"name":"agent:needs-human"}]}' >"$TMP/queued-human.json"
if (cd "$OVERLAY_ROOT" && run "feat/issue-7-thing" "$TMP/queued-human.json" 7 >/dev/null 2>&1); then
  echo "FAIL: agent:needs-human must block even when overlay sets blockLabels" >&2
  exit 1
fi
printf '%s' '{"number":7,"state":"OPEN","labels":[{"name":"priority:P2"},{"name":"queued"},{"name":"blocked"}]}' >"$TMP/queued-blocked.json"
if (cd "$OVERLAY_ROOT" && run "feat/issue-7-thing" "$TMP/queued-blocked.json" 7 >/dev/null 2>&1); then
  echo "FAIL: custom blockLabels must block start" >&2
  exit 1
fi
(cd "$OVERLAY_ROOT" && run "feat/issue-7-thing" "$TMP/queued-blocked.json" 7 --allow-human-required >/dev/null) || {
  echo "FAIL: --allow-human-required should skip configured blocking-label checks" >&2
  exit 1
}

# PASS: repo overlay can disable the priority-label requirement.
NO_PRIORITY_ROOT="$TMP/no-priority-repo"
mkdir -p "$NO_PRIORITY_ROOT/.issue-lane"
cat >"$NO_PRIORITY_ROOT/.issue-lane/repo.json" <<'JSON'
{
  "startGates": {
    "requirePriorityLabel": false
  }
}
JSON
(cd "$NO_PRIORITY_ROOT" && run "feat/issue-7-thing" "$TMP/nopri.json" 7 >/dev/null) || {
  echo "FAIL: requirePriorityLabel:false should allow missing priority labels" >&2
  exit 1
}

# FAIL: empty requireLabels overlay must fail closed (not disable status:ready)
EMPTY_REQUIRE_ROOT="$TMP/empty-require-repo"
mkdir -p "$EMPTY_REQUIRE_ROOT/.issue-lane"
printf '%s' '{"startGates":{"requireLabels":[]}}' >"$EMPTY_REQUIRE_ROOT/.issue-lane/repo.json"
if (cd "$EMPTY_REQUIRE_ROOT" && run "feat/issue-7-thing" "$TMP/ready.json" 7 >/dev/null 2>&1); then
  echo "FAIL: empty requireLabels overlay should fail closed" >&2
  exit 1
fi
# A malformed overlay is a config error, not a readiness toggle: --allow-unready must not override it.
if (cd "$EMPTY_REQUIRE_ROOT" && run "feat/issue-7-thing" "$TMP/ready.json" 7 --allow-unready >/dev/null 2>&1); then
  echo "FAIL: empty requireLabels overlay should fail closed even with --allow-unready" >&2
  exit 1
fi

# FAIL: two priority labels (priority-label-count)
printf '%s' '{"number":7,"state":"OPEN","labels":[{"name":"priority:P1"},{"name":"priority:P2"},{"name":"status:ready"}]}' >"$TMP/multipri.json"
if run "feat/issue-7-thing" "$TMP/multipri.json" 7 >/dev/null 2>&1; then echo "FAIL: multiple priority labels should fail" >&2; exit 1; fi

echo "test-check-issue-ready: all cases passed"
