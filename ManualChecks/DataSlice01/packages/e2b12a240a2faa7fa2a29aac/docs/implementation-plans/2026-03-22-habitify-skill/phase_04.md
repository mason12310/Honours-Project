# Habitify Skill Implementation Plan — Phase 4

**Goal:** Create the `habitify-log` and `habitify-note` scripts to complete the write-path surface — partial progress logging and note attachment.

**Architecture:** Two directly executable Python scripts following the same structure as `habitify-complete`: PEP 723 shebang, `HABITIFY_API_KEY` check, name resolution via GET /habits. `habitify-log` posts to POST /logs with a user-supplied value; `habitify-note` posts to POST /notes with text content and an ISO timestamp. Each script embeds `resolve_habit` directly (not imported from a shared module) — intentional per the lettabot one-script-per-command convention.

**Tech Stack:** Python 3.11+, uv 0.9.0, requests library (via PEP 723), Habitify REST API

**Scope:** 4 phases from original design (phases 1-4)

**Codebase verified:** 2026-03-22

---

## Acceptance Criteria Coverage

This phase implements and tests:

### habitify-skill.AC4: Agent can log partial progress
- **habitify-skill.AC4.1 Success:** `habitify-log "Read Books" 15` posts a 15 min log entry and returns JSON
- **habitify-skill.AC4.2 Success:** Unit type is inferred from the habit's goal automatically
- **habitify-skill.AC4.3 Failure:** Habit with no goal exits 2 with message to use `habitify-complete` instead
- **habitify-skill.AC4.4 Failure:** Non-numeric value argument exits 2 with usage error

### habitify-skill.AC5: Agent can add notes
- **habitify-skill.AC5.1 Success:** `habitify-note "Read Books" "Did it on the train"` posts note and returns JSON
- **habitify-skill.AC5.2 Success:** Note is associated with the correct habit ID
- **habitify-skill.AC5.3 Failure:** Unknown habit name exits 2 with helpful message

---

<!-- START_SUBCOMPONENT_A (tasks 1-2) -->

<!-- START_TASK_1 -->
### Task 1: Create habitify-log script

**Verifies:** habitify-skill.AC4.1, habitify-skill.AC4.2, habitify-skill.AC4.3, habitify-skill.AC4.4

**Files:**
- Create: `habitify-log`

**Step 1: Create the script**

Create `/Users/wsargent/work/habitify-skill/habitify-log` with the following content:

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
        description="Log partial progress toward a goal-based Habitify habit",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("habit_name", help="Habit name or partial name (case-insensitive)")
    parser.add_argument("value", help="Numeric progress value to log")
    parser.add_argument(
        "--date",
        default=date.today().isoformat(),
        metavar="YYYY-MM-DD",
        help="Date to log for (default: today)",
    )
    args = parser.parse_args()

    try:
        value = float(args.value)
    except ValueError:
        print(
            f"Error: value must be a number, got '{args.value}'.\n"
            f"Usage: habitify-log <habit-name> <numeric-value> [--date YYYY-MM-DD]",
            file=sys.stderr,
        )
        sys.exit(2)

    api_key = os.environ.get("HABITIFY_API_KEY")
    if not api_key:
        print(
            "Error: HABITIFY_API_KEY environment variable is not set.\n"
            "Set it with: export HABITIFY_API_KEY=your_api_key",
            file=sys.stderr,
        )
        sys.exit(1)

    habit = resolve_habit(api_key, args.habit_name)
    habit_name = habit["name"]
    goal = habit.get("goal")

    if not goal:
        print(
            f"Error: '{habit_name}' has no numeric goal. "
            "Use habitify-complete to mark it done instead.",
            file=sys.stderr,
        )
        sys.exit(2)

    headers = {"Authorization": api_key}
    payload = {
        "value": value,
        "unit_type": goal["unit_type"],
        "target_date": args.date,
    }

    try:
        resp = requests.post(
            f"{API_BASE}/logs/{habit['id']}",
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

    result = {
        "habit": habit_name,
        "logged": value,
        "unit": goal["unit_type"],
        "date": args.date,
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
```

**Step 2: Make executable**

```bash
chmod +x habitify-log
```

**Step 3: Commit**

```bash
git add habitify-log
git commit -m "feat: add habitify-log script"
```
<!-- END_TASK_1 -->

<!-- START_TASK_2 -->
### Task 2: Verify habitify-log script

**Verifies:** habitify-skill.AC4.1, habitify-skill.AC4.2, habitify-skill.AC4.3, habitify-skill.AC4.4

**Files:** None (verification only)

**Step 1: Verify AC4.4 — non-numeric value exits 2**

```bash
./habitify-log "Read Books" "lots"
```

Expected: Exits 2. stderr:
```
Error: value must be a number, got 'lots'.
Usage: habitify-log <habit-name> <numeric-value> [--date YYYY-MM-DD]
```

**Step 2: Verify AC4.3 — no-goal habit exits 2 with helpful message**

Using a habit with `"goal": null` from `habitify-list --status all`:

```bash
./habitify-log "Meditate" 1
```

Expected: Exits 2. stderr:
```
Error: 'Meditate' has no numeric goal. Use habitify-complete to mark it done instead.
```

**Step 3: Verify AC4.1 and AC4.2 — logs partial progress with correct unit**

Using a goal-based habit (e.g., "Read Books" with goal of 30 min):

```bash
./habitify-log "Read Books" 15
```

Expected: Exits 0. stdout:
```json
{
  "habit": "Read Books",
  "logged": 15.0,
  "unit": "min",
  "date": "2026-03-22"
}
```

Verify on Habitify that 15 min is logged for the habit.
<!-- END_TASK_2 -->

<!-- END_SUBCOMPONENT_A -->

<!-- START_SUBCOMPONENT_B (tasks 3-4) -->

<!-- START_TASK_3 -->
### Task 3: Create habitify-note script

**Verifies:** habitify-skill.AC5.1, habitify-skill.AC5.2, habitify-skill.AC5.3

**Files:**
- Create: `habitify-note`

**Step 1: Create the script**

Create `/Users/wsargent/work/habitify-skill/habitify-note` with the following content:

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
from datetime import date, datetime, timezone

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
        description="Attach a text note to a Habitify habit",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("habit_name", help="Habit name or partial name (case-insensitive)")
    parser.add_argument("text", help="Note text to attach")
    parser.add_argument(
        "--date",
        default=date.today().isoformat(),
        metavar="YYYY-MM-DD",
        help="Date to associate note with (default: today)",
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

    headers = {"Authorization": api_key}
    # Use midnight UTC on the target date so backfilling works correctly
    created_at = datetime.fromisoformat(args.date).replace(tzinfo=timezone.utc).isoformat()
    payload = {"created": created_at, "content": args.text}

    try:
        resp = requests.post(
            f"{API_BASE}/notes/{habit_id}",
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

    result = {"habit": habit_name, "note": args.text, "date": args.date}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
```

**Step 2: Make executable**

```bash
chmod +x habitify-note
```

**Step 3: Commit**

```bash
git add habitify-note
git commit -m "feat: add habitify-note script"
```
<!-- END_TASK_3 -->

<!-- START_TASK_4 -->
### Task 4: Verify habitify-note script

**Verifies:** habitify-skill.AC5.1, habitify-skill.AC5.2, habitify-skill.AC5.3

**Files:** None (verification only)

**Step 1: Verify AC5.3 — unknown habit name exits 2**

```bash
./habitify-note "zzz-nonexistent-xyz" "some note"
```

Expected: Exits 2. stderr:
```
No habit found matching 'zzz-nonexistent-xyz'. Run habitify-list to see habits.
```

**Step 2: Verify AC5.1 and AC5.2 — posts note and returns JSON**

```bash
./habitify-note "Read Books" "Did it on the train"
```

Expected: Exits 0. stdout:
```json
{
  "habit": "Read Books",
  "note": "Did it on the train",
  "date": "2026-03-22"
}
```

Verify on Habitify that the note appears on the Read Books habit.
<!-- END_TASK_4 -->

<!-- END_SUBCOMPONENT_B -->
