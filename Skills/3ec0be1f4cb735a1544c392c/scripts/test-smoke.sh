#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
SKILL_DIR="$(cd "$SCRIPT_DIR/.." && pwd -P)"
SKILL_MD="$SKILL_DIR/SKILL.md"

test -f "$SKILL_MD" || { echo "missing issue-workflow SKILL.md" >&2; exit 1; }
ROUTING_TABLE="$(awk '
  /^## Routing Table$/ { flag = 1; next }
  /^## / && flag { flag = 0 }
  flag { print }
' "$SKILL_MD")"

grep -q '^name: issue-workflow' "$SKILL_MD" || { echo "missing issue-workflow name" >&2; exit 1; }
grep -q 'disable-model-invocation: true' "$SKILL_MD" || { echo "missing disable-model-invocation" >&2; exit 1; }
grep -q 'Using the issue-workflow skill.' "$SKILL_MD" || { echo "missing announce line" >&2; exit 1; }
grep -Fq 'audit-and-fix' "$SKILL_MD" || { echo "missing audit-and-fix discovery description" >&2; exit 1; }

for specialist in repo-setup issue-intake feature-breakdown issue-next issue-status issue-standup issue-doctor code-audit-fix issue-lane; do
  grep -Eq "^[|].*[|].*[|] \`$specialist\` [|]$" <<<"$ROUTING_TABLE" || {
    echo "missing routing table specialist: $specialist" >&2
    exit 1
  }
done
! grep -Eq "^[|].*[|].*[|] \`code-audit\` [|]$" <<<"$ROUTING_TABLE" || {
  echo "issue-workflow must not route bare code-audit; it is a direct review skill" >&2
  exit 1
}
grep -Fq 'bare read-only audit request' "$SKILL_MD" || { echo "missing bare audit direct policy" >&2; exit 1; }
grep -Fq 'audit and fix' "$SKILL_MD" || { echo "missing audit-and-fix route wording" >&2; exit 1; }

grep -Fq 'must not call `gh` directly' "$SKILL_MD" || { echo "missing direct gh ban" >&2; exit 1; }
grep -Fq 'must not create branches directly' "$SKILL_MD" || { echo "missing branch creation ban" >&2; exit 1; }
grep -Fq 'must not create or edit GitHub issues directly' "$SKILL_MD" || { echo "missing direct issue write ban" >&2; exit 1; }
grep -Fq 'ask one concise clarification question' "$SKILL_MD" || { echo "missing ambiguity policy" >&2; exit 1; }
grep -Fq 'Read-only routes may run immediately' "$SKILL_MD" || { echo "missing read-only policy" >&2; exit 1; }
grep -Fq 'GitHub write routes must preserve confirmation' "$SKILL_MD" || { echo "missing write confirmation policy" >&2; exit 1; }
grep -Fq 'Lane execution must run through `issue-lane`' "$SKILL_MD" || { echo "missing lane execution policy" >&2; exit 1; }
grep -Fq 'ranking,' "$SKILL_MD" || { echo "missing specialist-owned ranking policy" >&2; exit 1; }
grep -Fq 'reporting,' "$SKILL_MD" || { echo "missing specialist-owned reporting policy" >&2; exit 1; }

bash -n "$SCRIPT_DIR/test-smoke.sh"

echo "issue-workflow smoke ok"
