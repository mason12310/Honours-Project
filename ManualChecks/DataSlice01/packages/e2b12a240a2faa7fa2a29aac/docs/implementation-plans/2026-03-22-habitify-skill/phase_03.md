# Habitify Skill Implementation Plan — Phase 3

**Goal:** Create the `habitify-complete` script so the agent can mark any habit done by name, regardless of whether it has a numeric goal.

**Architecture:** Directly executable Python script. Resolves habit name via GET /habits (case-insensitive substring match). Branches on goal presence: no goal → PUT /status/:id; goal present → POST /logs/:id with full goal value. Name resolution errors exit 2; API errors exit 1. The `resolve_habit` helper is embedded directly in this script (not imported from a shared module) — this is intentional per the lettabot one-script-per-command convention.

**Tech Stack:** Python 3.11+, uv 0.9.0, requests library (via PEP 723), Habitify REST API

**Scope:** 4 phases from original design (phases 1-4)

**Codebase verified:** 2026-03-22

---

## Acceptance Criteria Coverage

This phase implements and tests:

### habitify-skill.AC3: Agent can mark a habit complete
- **habitify-skill.AC3.1 Success:** `habitify-complete "Read Books"` marks a goal-based habit done via logs endpoint
- **habitify-skill.AC3.2 Success:** `habitify-complete "Meditate"` marks a no-goal habit done via status endpoint
- **habitify-skill.AC3.3 Success:** Output JSON confirms habit name, status, and date
- **habitify-skill.AC3.4 Failure:** Unknown habit name exits 2 with message directing user to `habitify-list`
- **habitify-skill.AC3.5 Failure:** Ambiguous name (multiple matches) exits 2 listing all matching names
- **habitify-skill.AC3.6 Edge:** Case-insensitive match — `"read books"` matches `"Read Books"`

---

<!-- START_SUBCOMPONENT_A (tasks 1-2) -->

<!-- START_TASK_1 -->
### Task 1: Create habitify-complete script

**Verifies:** habitify-skill.AC3.1, habitify-skill.AC3.2, habitify-skill.AC3.3, habitify-skill.AC3.4, habitify-skill.AC3.5, habitify-skill.AC3.6

**Files:**
- Create: `habitify-complete`

**Step 1: Create the script**

Create `/Users/wsargent/work/habitify-skill/habitify-complete` with the following content:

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


def resolve_habit(api_key: str, name_query: str) -> dict:
    """Resolve a habit name to a habit object via case-insensitive substring match.

    Exits 2 if no match or multiple matches found.
    """
    headers = {"Authorization": api_key}
    try:
        resp = requests.get(f"{API_BASE}/habits", headers=headers, timeout=10)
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
    query_lower = name_query.lower()
    matches = [h for h in habits if query_lower in h["name"].lower()]

    if len(matches) == 0:
        print(
            f"No habit found matching '{name_query}'. Run habitify-list to see habits.",
            file=sys.stderr,
        )
        sys.exit(2)

    if len(matches) > 1:
        names = ", ".join(m["name"] for m in matches)
        print(
            f"Multiple habits match '{name_query}': {names}. Be more specific.",
            file=sys.stderr,
        )
        sys.exit(2)

    return matches[0]


def main():
    parser = argparse.ArgumentParser(
        description="Mark a Habitify habit as complete",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("habit_name", help="Habit name or partial name (case-insensitive)")
    parser.add_argument(
        "--date",
        default=date.today().isoformat(),
        metavar="YYYY-MM-DD",
        help="Date to mark complete (default: today)",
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

    habit = resolve_habit(api_key, args.habit_name)
    habit_id = habit["id"]
    habit_name = habit["name"]
    goal = habit.get("goal")

    headers = {"Authorization": api_key}

    if goal:
        # Goal-based habit: complete via POST /logs with full goal value
        payload = {
            "value": goal["value"],
            "unit_type": goal["unit_type"],
            "target_date": args.date,
        }
        try:
            resp = requests.post(
                f"{API_BASE}/logs/{habit_id}",
                headers=headers,
                json=payload,
                timeout=10,
            )
        except requests.exceptions.ConnectionError as e:
            print(f"Error: Could not connect to Habitify API: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        # No-goal habit: complete via PUT /status
        payload = {"status": "completed", "target_date": args.date}
        try:
            resp = requests.put(
                f"{API_BASE}/status/{habit_id}",
                headers=headers,
                json=payload,
                timeout=10,
            )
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

    result = {"habit": habit_name, "status": "completed", "date": args.date}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
```

**Step 2: Make executable**

```bash
chmod +x habitify-complete
```

**Step 3: Commit**

```bash
git add habitify-complete
git commit -m "feat: add habitify-complete script"
```
<!-- END_TASK_1 -->

<!-- START_TASK_2 -->
### Task 2: Verify habitify-complete script

**Verifies:** habitify-skill.AC3.1, habitify-skill.AC3.2, habitify-skill.AC3.3, habitify-skill.AC3.4, habitify-skill.AC3.5, habitify-skill.AC3.6

**Files:** None (verification only)

**Step 1: Verify AC3.4 — unknown habit name exits 2**

```bash
./habitify-complete "zzz-nonexistent-habit-xyz"
```

Expected: Exits with code 2. stderr contains:
```
No habit found matching 'zzz-nonexistent-habit-xyz'. Run habitify-list to see habits.
```

Verify exit code:
```bash
echo $?
```
Expected: `2`

**Step 2: Verify AC3.5 — ambiguous name exits 2 listing matches**

First find a common prefix shared by two habits (check `habitify-list --status all` to identify one). Then run:

```bash
./habitify-complete "a"
```

If multiple habits contain "a" in their name, expected: Exits with code 2. stderr contains:
```
Multiple habits match 'a': HabitName1, HabitName2, .... Be more specific.
```

**Step 3: Verify AC3.6 — case-insensitive match**

Using a habit you know exists (check `habitify-list --status all`), run with lowercase:

```bash
./habitify-complete "read books"
```

Expected: Same result as `./habitify-complete "Read Books"` — completes successfully.

**Step 4: Verify AC3.2 — no-goal habit marked complete via status endpoint**

Identify a no-goal habit from `habitify-list` (one where `"goal": null`). Run:

```bash
./habitify-complete "HabitName"
```

Expected: Exits 0. stdout:
```json
{
  "habit": "HabitName",
  "status": "completed",
  "date": "2026-03-22"
}
```

Verify on Habitify that the habit shows as completed.

**Step 5: Verify AC3.1 and AC3.3 — goal-based habit marked complete via logs endpoint**

Identify a goal-based habit from `habitify-list` (one where `"goal"` is not null). Run:

```bash
./habitify-complete "HabitName"
```

Expected: Exits 0. stdout:
```json
{
  "habit": "HabitName",
  "status": "completed",
  "date": "2026-03-22"
}
```

Verify on Habitify that the habit shows as completed with full goal value logged.

**Note:** Steps 2-5 require `HABITIFY_API_KEY` to be set. Steps 1 (unknown name) can be run without a real key if you modify the test to use an invalid key first — the name resolution will still fail correctly since it calls the API to list habits.
<!-- END_TASK_2 -->

<!-- END_SUBCOMPONENT_A -->
