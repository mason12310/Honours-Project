#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
SCRIPT="$HERE/mark-merged-dev.mjs"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

cat >"$TMP/gh" <<'STUB'
#!/usr/bin/env bash
printf '%s\n' "$*" >>"$GHLOG"
if [[ "$1" == "pr" && "$2" == "view" ]]; then
  cat "$PR_FIXTURE"
  exit 0
fi
if [[ "$1" == "issue" && "$2" == "edit" ]]; then
  exit 0
fi
exit 1
STUB
chmod +x "$TMP/gh"

cat >"$TMP/merged-dev.json" <<'JSON'
{
  "number": 40,
  "state": "MERGED",
  "baseRefName": "dev",
  "mergedAt": "2026-06-18T12:00:00Z",
  "closingIssuesReferences": [{"number": 120}]
}
JSON

GHLOG="$TMP/gh.log" GH_CMD="$TMP/gh" PR_FIXTURE="$TMP/merged-dev.json" \
  node "$SCRIPT" 120 --pr 40 >"$TMP/dry.out"
grep -q 'would mark issue #120 as status:merged-dev from PR #40' "$TMP/dry.out"
if grep -q 'issue edit' "$TMP/gh.log"; then
  echo "dry-run must not edit the issue" >&2
  cat "$TMP/gh.log" >&2
  exit 1
fi

GHLOG="$TMP/gh-yes.log" GH_CMD="$TMP/gh" PR_FIXTURE="$TMP/merged-dev.json" \
  node "$SCRIPT" 120 --pr 40 --yes >"$TMP/yes.out"
grep -q 'marked issue #120 as status:merged-dev from PR #40' "$TMP/yes.out"
grep -q 'issue edit 120 --remove-label status:ready --add-label status:merged-dev' "$TMP/gh-yes.log"

cat >"$TMP/wrong-base.json" <<'JSON'
{
  "number": 41,
  "state": "MERGED",
  "baseRefName": "main",
  "mergedAt": "2026-06-18T12:00:00Z",
  "closingIssuesReferences": [{"number": 120}]
}
JSON
if GHLOG="$TMP/gh-wrong-base.log" GH_CMD="$TMP/gh" PR_FIXTURE="$TMP/wrong-base.json" \
  node "$SCRIPT" 120 --pr 41 --yes >"$TMP/wrong-base.out" 2>"$TMP/wrong-base.err"; then
  echo "wrong base branch should fail" >&2
  exit 1
fi
grep -q 'PR #41 is not merged into dev' "$TMP/wrong-base.err"

cat >"$TMP/open-pr.json" <<'JSON'
{
  "number": 43,
  "state": "OPEN",
  "baseRefName": "dev",
  "mergedAt": null,
  "closingIssuesReferences": [{"number": 120}]
}
JSON
if GHLOG="$TMP/gh-open.log" GH_CMD="$TMP/gh" PR_FIXTURE="$TMP/open-pr.json" \
  node "$SCRIPT" 120 --pr 43 --yes >"$TMP/open.out" 2>"$TMP/open.err"; then
  echo "open PR should fail" >&2
  exit 1
fi
grep -q 'PR #43 is not merged into dev' "$TMP/open.err"

cat >"$TMP/no-mergedat.json" <<'JSON'
{
  "number": 44,
  "state": "MERGED",
  "baseRefName": "dev",
  "mergedAt": null,
  "closingIssuesReferences": [{"number": 120}]
}
JSON
if GHLOG="$TMP/gh-no-mergedat.log" GH_CMD="$TMP/gh" PR_FIXTURE="$TMP/no-mergedat.json" \
  node "$SCRIPT" 120 --pr 44 --yes >"$TMP/no-mergedat.out" 2>"$TMP/no-mergedat.err"; then
  echo "missing mergedAt should fail" >&2
  exit 1
fi
grep -q 'PR #44 is not merged into dev' "$TMP/no-mergedat.err"

cat >"$TMP/wrong-issue.json" <<'JSON'
{
  "number": 42,
  "state": "MERGED",
  "baseRefName": "dev",
  "mergedAt": "2026-06-18T12:00:00Z",
  "closingIssuesReferences": [{"number": 999}]
}
JSON
if GHLOG="$TMP/gh-wrong-issue.log" GH_CMD="$TMP/gh" PR_FIXTURE="$TMP/wrong-issue.json" \
  node "$SCRIPT" 120 --pr 42 --yes >"$TMP/wrong-issue.out" 2>"$TMP/wrong-issue.err"; then
  echo "unlinked PR should fail" >&2
  exit 1
fi
grep -q 'PR #42 does not close issue #120' "$TMP/wrong-issue.err"

# --help works without a positional issue argument and does not error.
node "$SCRIPT" --help >"$TMP/help.out"
grep -q 'usage: mark-merged-dev.mjs' "$TMP/help.out"

echo "test-mark-merged-dev: all cases passed"
