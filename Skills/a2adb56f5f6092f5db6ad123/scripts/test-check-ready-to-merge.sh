#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
SCRIPT="$HERE/check-ready-to-merge.mjs"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

cat >"$TMP/git" <<'STUB'
#!/usr/bin/env bash
if [[ "$1" == "rev-parse" && "$2" == "HEAD" ]]; then printf '%s\n' "$FAKE_HEAD"; exit 0; fi
if [[ "$1" == "status" && "$2" == "--porcelain" ]]; then printf '%s' "$FAKE_DIRTY"; exit 0; fi
exit 1
STUB
chmod +x "$TMP/git"

write_review() { # $1=workdir $2=json
  mkdir -p "$1/.issue-lane"
  printf '%s' "$2" >"$1/.issue-lane/review-19.json"
}

# Case 1: missing review file -> fail closed.
WORK="$TMP/missing"; mkdir -p "$WORK"; ( cd "$WORK"
  if GIT_CMD="$TMP/git" FAKE_HEAD="abc" FAKE_DIRTY="" node "$SCRIPT" 19 >out 2>err; then
    echo "missing file should fail" >&2; exit 1
  fi
  grep -q 'no recorded review for issue #19' err )

# Case 2: HEAD moved -> stale.
WORK="$TMP/stale"; write_review "$WORK" \
  '{"issue":19,"headSha":"old111","critical":0,"important":0,"minor":0,"readyToMerge":true}'
( cd "$WORK"
  if GIT_CMD="$TMP/git" FAKE_HEAD="new222" FAKE_DIRTY="" node "$SCRIPT" 19 >out 2>err; then
    echo "moved HEAD should fail" >&2; exit 1
  fi
  grep -q 'stale' err && grep -q 'HEAD moved' err )

# Case 3: dirty tree -> stale.
WORK="$TMP/dirty"; write_review "$WORK" \
  '{"issue":19,"headSha":"sha9","critical":0,"important":0,"minor":0,"readyToMerge":true}'
( cd "$WORK"
  if GIT_CMD="$TMP/git" FAKE_HEAD="sha9" FAKE_DIRTY=" M a.mjs" node "$SCRIPT" 19 >out 2>err; then
    echo "dirty tree should fail" >&2; exit 1
  fi
  grep -q 'uncommitted changes' err )

# Case 4: not ready -> fail with counts.
WORK="$TMP/notready"; write_review "$WORK" \
  '{"issue":19,"headSha":"sha9","critical":1,"important":0,"minor":2,"readyToMerge":false}'
( cd "$WORK"
  if GIT_CMD="$TMP/git" FAKE_HEAD="sha9" FAKE_DIRTY="" node "$SCRIPT" 19 >out 2>err; then
    echo "not ready should fail" >&2; exit 1
  fi
  grep -q 'not ready to merge' err
  grep -q 'Critical: 1; Important: 0; Minor: 2' err )

# Case 5: all good -> exit 0.
WORK="$TMP/ok"; write_review "$WORK" \
  '{"issue":19,"headSha":"sha9","critical":0,"important":0,"minor":0,"readyToMerge":true}'
( cd "$WORK"
  GIT_CMD="$TMP/git" FAKE_HEAD="sha9" FAKE_DIRTY="" node "$SCRIPT" 19 >out
  grep -q 'issue #19 ready to merge' out )

# Case 6: ready with Minor findings -> exit 0, message reflects the real Minor count.
WORK="$TMP/okminor"; write_review "$WORK" \
  '{"issue":19,"headSha":"sha9","critical":0,"important":0,"minor":3,"readyToMerge":true}'
( cd "$WORK"
  GIT_CMD="$TMP/git" FAKE_HEAD="sha9" FAKE_DIRTY="" node "$SCRIPT" 19 >out
  grep -q 'issue #19 ready to merge' out
  grep -q 'Minor: 3' out )

echo "test-check-ready-to-merge: all cases passed"
