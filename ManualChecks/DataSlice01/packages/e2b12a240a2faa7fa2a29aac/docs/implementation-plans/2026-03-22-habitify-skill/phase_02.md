# Habitify Skill Implementation Plan — Phase 2

**Goal:** Create the `habitify-list` executable script so the agent can read today's habits and filter by status.

**Architecture:** Single directly-executable Python script using PEP 723 inline metadata. Calls GET /journal with `target_date` and `order_by=status` params. Filters results client-side by status bucket. Outputs a JSON array to stdout; errors go to stderr.

**Tech Stack:** Python 3.11+, uv 0.9.0, requests library (via PEP 723), Habitify REST API

**Scope:** 4 phases from original design (phases 1-4)

**Codebase verified:** 2026-03-22

---

## Acceptance Criteria Coverage

This phase implements and tests:

### habitify-skill.AC2: Agent can list today's habits
- **habitify-skill.AC2.1 Success:** `habitify-list` returns JSON array of incomplete habits for today by default
- **habitify-skill.AC2.2 Success:** `habitify-list --status all` includes completed and skipped habits
- **habitify-skill.AC2.3 Success:** `habitify-list --date 2026-03-01` returns habits for that specific date
- **habitify-skill.AC2.4 Success:** Empty result returns `[]` (not an error) when all habits are done
- **habitify-skill.AC2.5 Failure:** Missing `HABITIFY_API_KEY` exits 1 with descriptive message

---

<!-- START_SUBCOMPONENT_A (tasks 1-2) -->

<!-- START_TASK_1 -->
### Task 1: Create habitify-list script

**Verifies:** habitify-skill.AC2.1, habitify-skill.AC2.2, habitify-skill.AC2.3, habitify-skill.AC2.4, habitify-skill.AC2.5

**Files:**
- Create: `habitify-list`

**Step 1: Create the script**

Create `/Users/wsargent/work/habitify-skill/habitify-list` with the following content:

```python
#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
# ]
# ///

import argparse
import json
import os
import sys
from datetime import date

import requests

API_BASE = "https://api.habitify.me"

INCOMPLETE_STATUSES = {"none", "in_progress"}
COMPLETE_STATUSES = {"completed", "skipped"}


def main():
    parser = argparse.ArgumentParser(
        description="List Habitify habits for a date",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--date",
        default=date.today().isoformat(),
        metavar="YYYY-MM-DD",
        help="Date to query (default: today)",
    )
    parser.add_argument(
        "--status",
        choices=["incomplete", "complete", "all"],
        default="incomplete",
        help="Filter by completion status (default: incomplete)",
    )
    args = parser.parse_args()

    api_key = os.environ.get("HABITIFY_API_KEY")
    if not api_key:
        print(
            "Error: HABITIFY_API_KEY environment variable is not set.\n"
            "Set it with: export HABITIFY_API_KEY=your_api_key",
            file=sys.stderr,
        )
        sys.exit(1)

    headers = {"Authorization": api_key}
    params = {"target_date": args.date, "order_by": "status"}

    try:
        resp = requests.get(f"{API_BASE}/journal", headers=headers, params=params, timeout=10)
    except requests.exceptions.ConnectionError as e:
        print(f"Error: Could not connect to Habitify API: {e}", file=sys.stderr)
        sys.exit(1)

    if resp.status_code == 401:
        print("Error: Invalid HABITIFY_API_KEY. Check your API key.", file=sys.stderr)
        sys.exit(1)

    try:
        resp.raise_for_status()
    except requests.exceptions.HTTPError as e:
        print(f"Error: Habitify API returned {resp.status_code}: {e}", file=sys.stderr)
        sys.exit(1)

    habits = resp.json().get("data", [])

    if args.status == "incomplete":
        habits = [h for h in habits if h.get("status") in INCOMPLETE_STATUSES]
    elif args.status == "complete":
        habits = [h for h in habits if h.get("status") in COMPLETE_STATUSES]
    # "all" — no filter

    result = []
    for h in habits:
        goal = h.get("goal")
        goal_str = None
        progress_str = None

        if goal:
            goal_str = f"{goal['value']} {goal['unit_type']} daily"
            progress = h.get("progress")
            if progress:
                current = progress.get("current_value", 0)
                target = progress.get("target_value", goal["value"])
                unit = progress.get("unit_type", goal["unit_type"])
                progress_str = f"{current}/{target} {unit}"

        result.append({
            "id": h["id"],
            "name": h["name"],
            "status": h.get("status"),
            "goal": goal_str,
            "progress": progress_str,
        })

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
```

**Step 2: Make executable**

```bash
chmod +x habitify-list
```

**Step 3: Commit**

```bash
git add habitify-list
git commit -m "feat: add habitify-list script"
```
<!-- END_TASK_1 -->

<!-- START_TASK_2 -->
### Task 2: Verify habitify-list script

**Verifies:** habitify-skill.AC2.1, habitify-skill.AC2.2, habitify-skill.AC2.3, habitify-skill.AC2.4, habitify-skill.AC2.5

**Files:** None (verification only)

**Step 1: Verify AC2.5 — missing API key exits 1 with descriptive message**

```bash
HABITIFY_API_KEY= ./habitify-list
```

Expected: Exits with code 1. stderr contains:
```
Error: HABITIFY_API_KEY environment variable is not set.
Set it with: export HABITIFY_API_KEY=your_api_key
```

Verify exit code:
```bash
echo $?
```
Expected: `1`

**Step 2: Verify AC2.1 — returns JSON array of incomplete habits for today**

```bash
./habitify-list
```

Expected: A JSON array printed to stdout. Each element has `id`, `name`, `status`, `goal`, `progress` keys. Status values are `"none"` or `"in_progress"` only.

**Step 3: Verify AC2.2 — --status all includes completed and skipped habits**

```bash
./habitify-list --status all
```

Expected: Larger JSON array including habits with status `"completed"` or `"skipped"`.

**Step 4: Verify AC2.3 — --date returns habits for that specific date**

```bash
./habitify-list --date 2026-03-01
```

Expected: JSON array for March 1, 2026 (may be empty `[]` if no habits were tracked that day — that's acceptable per AC2.4).

**Step 5: Verify AC2.4 — empty result returns [] not an error**

If `--date 2026-03-01` returned `[]` above, AC2.4 is verified. Otherwise, run with a future date:

```bash
./habitify-list --date 2099-01-01
```

Expected: `[]` printed to stdout, exit code 0.

**Note:** Steps 2-5 require `HABITIFY_API_KEY` to be set in the environment. If the key is not available at implementation time, verify Steps 2-5 can be deferred to integration testing and AC2.5 is sufficient for unit verification.
<!-- END_TASK_2 -->

<!-- END_SUBCOMPONENT_A -->
