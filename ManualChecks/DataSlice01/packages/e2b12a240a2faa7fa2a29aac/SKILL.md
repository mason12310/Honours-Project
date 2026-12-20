---
name: habitify
description: Manage Habitify habits for accountability bot workflows — list today's habits, mark them complete, log partial progress, and add notes.
requires:
  bins:
    - uv
  env:
    - HABITIFY_API_KEY
install:
  - kind: brew
    formula: uv
---

# Habitify Skill

This skill connects to the Habitify habit-tracking app. Use it during accountability check-ins to review a user's habits for the day and update them as the user reports back.

## Commands

### habitify-list

List habits for today (or a specific date).

```
habitify-list [--date YYYY-MM-DD] [--status incomplete|complete|all]
```

- Default: today's incomplete habits
- `--status all`: includes completed and skipped habits
- `--status complete`: only completed/skipped habits
- Returns a JSON array; empty array `[]` means all habits are done

**When to use:** At the start of a check-in to see what the user still needs to do.

### habitify-complete

Mark a habit as done.

```
habitify-complete <habit-name> [--date YYYY-MM-DD]
```

- Accepts a partial, case-insensitive habit name (e.g. `"read"` matches `"Read Books"`)
- Automatically handles goal-based habits (uses logs endpoint) vs simple habits (uses status endpoint)
- Exits 2 if name is ambiguous or not found

**When to use:** When the user says they completed a habit.

### habitify-log

Log partial progress toward a goal-based habit.

```
habitify-log <habit-name> <value> [--date YYYY-MM-DD]
```

- `value` must be numeric
- Unit is inferred from the habit's goal (e.g. `min`, `rep`)
- Only works for habits with a numeric goal; exits 2 for no-goal habits

**When to use:** When the user reports partial progress (e.g. "I read for 15 minutes").

### habitify-note

Attach a note to a habit.

```
habitify-note <habit-name> <text> [--date YYYY-MM-DD]
```

**When to use:** When the user shares context about a habit (e.g. "did it on the train").

## Workflow

1. Run `habitify-list` to see outstanding habits
2. As the user reports each habit, call the appropriate command
3. Re-run `habitify-list` at the end to confirm all habits are marked

## Important Notes

- **Not idempotent:** Calling `habitify-complete` or `habitify-log` twice will post duplicate entries. Check `habitify-list` first if unsure.
- **Name matching:** All write commands accept partial names. If a name matches multiple habits, the command exits with an error listing the matches — ask the user to be more specific.
- **Backfilling:** All commands accept `--date YYYY-MM-DD` to update past dates.
