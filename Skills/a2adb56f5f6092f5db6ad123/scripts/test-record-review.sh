#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
SCRIPT="$HERE/record-review.mjs"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

# Stub git: FAKE_HEAD drives rev-parse HEAD, FAKE_DIRTY drives status --porcelain.
cat >"$TMP/git" <<'STUB'
#!/usr/bin/env bash
if [[ "$1" == "rev-parse" && "$2" == "HEAD" ]]; then printf '%s\n' "$FAKE_HEAD"; exit 0; fi
if [[ "$1" == "status" && "$2" == "--porcelain" ]]; then printf '%s' "$FAKE_DIRTY"; exit 0; fi
exit 1
STUB
chmod +x "$TMP/git"

# Case 1: clean tree, zero blockers -> readyToMerge yes, file written, standard line printed.
WORK="$TMP/case1"; mkdir -p "$WORK"; ( cd "$WORK"
  GIT_CMD="$TMP/git" FAKE_HEAD="abc123def456" FAKE_DIRTY="" \
    node "$SCRIPT" 19 --critical 0 --important 0 --minor 0 >out.txt )
grep -q 'Ready to merge: yes; Critical: 0; Important: 0; Minor: 0' "$WORK/out.txt"
test -f "$WORK/.issue-lane/review-19.json"
grep -q '"headSha": "abc123def456"' "$WORK/.issue-lane/review-19.json"
grep -q '"readyToMerge": true' "$WORK/.issue-lane/review-19.json"

# Case 2: clean tree, blockers present -> readyToMerge no.
WORK="$TMP/case2"; mkdir -p "$WORK"; ( cd "$WORK"
  GIT_CMD="$TMP/git" FAKE_HEAD="abc123" FAKE_DIRTY="" \
    node "$SCRIPT" 19 --critical 1 --important 2 --minor 3 >out.txt )
grep -q 'Ready to merge: no; Critical: 1; Important: 2; Minor: 3' "$WORK/out.txt"
grep -q '"readyToMerge": false' "$WORK/.issue-lane/review-19.json"

# Case 2b: clean tree, only Minor findings -> readyToMerge yes (Minor does not block).
WORK="$TMP/case2b"; mkdir -p "$WORK"; ( cd "$WORK"
  GIT_CMD="$TMP/git" FAKE_HEAD="abc123" FAKE_DIRTY="" \
    node "$SCRIPT" 19 --critical 0 --important 0 --minor 4 >out.txt )
grep -q 'Ready to merge: yes; Critical: 0; Important: 0; Minor: 4' "$WORK/out.txt"
grep -q '"readyToMerge": true' "$WORK/.issue-lane/review-19.json"

# Case 3: dirty tree -> fails closed, no file written.
WORK="$TMP/case3"; mkdir -p "$WORK"; ( cd "$WORK"
  if GIT_CMD="$TMP/git" FAKE_HEAD="abc123" FAKE_DIRTY=" M skills/x.mjs" \
      node "$SCRIPT" 19 --critical 0 --important 0 --minor 0 >out.txt 2>err.txt; then
    echo "dirty tree should fail" >&2; exit 1
  fi
  grep -q 'working tree is dirty' err.txt
  test ! -f .issue-lane/review-19.json )

# Case 4: missing a required count -> arg error (exit 2).
WORK="$TMP/case4"; mkdir -p "$WORK"; ( cd "$WORK"
  if GIT_CMD="$TMP/git" FAKE_HEAD="abc123" FAKE_DIRTY="" \
      node "$SCRIPT" 19 --critical 0 --important 0 >out.txt 2>err.txt; then
    echo "missing --minor should fail" >&2; exit 1
  fi
  grep -q 'usage: record-review.mjs' err.txt )

# Case 5: --help works without positional args.
node "$SCRIPT" --help >"$TMP/help.out"
grep -q 'usage: record-review.mjs' "$TMP/help.out"

echo "test-record-review: all cases passed"
