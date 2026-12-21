# Human Test Plan: Habitify Skill

## Prerequisites

- A working lettabot installation with a project directory
- The habitify-skill directory at `/Users/wsargent/work/habitify-skill`
- `uv` installed and on PATH
- A valid `HABITIFY_API_KEY` environment variable set
- The Habitify account must contain at least one goal-based habit (e.g., a habit tracking minutes) and at least one no-goal habit (simple check-off)
- Unit tests passing: `cd /Users/wsargent/work/habitify-skill && uv run pytest tests/ -k "missing_api_key or non_numeric"`

## Phase 1: Skill Discovery (AC1)

| Step | Action | Expected |
|------|--------|----------|
| 1.1 | Symlink the skill: `ln -s /Users/wsargent/work/habitify-skill /path/to/lettabot-project/.skills/habitify` | Symlink created successfully |
| 1.2 | Run `lettabot skills status` | "habitify" appears in the skill list |
| 1.3 | Ensure `uv` is on PATH and `HABITIFY_API_KEY` is set, then run `lettabot skills status` | Skill shows as **eligible** |
| 1.4 | Run `unset HABITIFY_API_KEY && lettabot skills status` | Skill shows as **ineligible** with reason mentioning missing env variable |
| 1.5 | Restore `HABITIFY_API_KEY`. Remove `uv` from PATH: `PATH=$(echo "$PATH" \| tr ':' '\n' \| grep -v uv \| tr '\n' ':')`. Run `lettabot skills status` | Skill shows as **ineligible** with reason mentioning missing binary. Restore PATH afterward |

## Phase 2: List Habits (AC2)

| Step | Action | Expected |
|------|--------|----------|
| 2.1 | Run `./habitify-list` | Exit code 0. Stdout is a JSON array. Each object has `id`, `name`, `status`, `goal`, `progress`. All status values are `"none"` or `"in_progress"` |
| 2.2 | Run `./habitify-list --status all` | Exit code 0. JSON array includes habits with status `"completed"` or `"skipped"` (superset of default output) |
| 2.3 | Run `./habitify-list --date 2026-03-01` | Exit code 0. Valid JSON array (may be empty or populated depending on account history) |
| 2.4 | Run `./habitify-list --date 2099-01-01` | Exit code 0. Stdout is `[]` |
| 2.5 | Run `env -u HABITIFY_API_KEY ./habitify-list` | Exit code 1. Stderr mentions `HABITIFY_API_KEY` |

## Phase 3: Complete Habits (AC3)

| Step | Action | Expected |
|------|--------|----------|
| 3.1 | Identify a goal-based habit name from step 2.1 output. Run `./habitify-complete "<goal-habit-name>" --date 2026-02-01` | Exit code 0. JSON output with `"status": "completed"` and correct habit name |
| 3.2 | Identify a no-goal habit name from step 2.1 output. Run `./habitify-complete "<no-goal-habit-name>" --date 2026-02-02` | Exit code 0. JSON output with `"status": "completed"` |
| 3.3 | Run `./habitify-complete "<habit-name>" --date 2026-02-03` | JSON output contains keys `habit`, `status`, `date`. The `date` field matches `2026-02-03` |
| 3.4 | Run `./habitify-complete "zzz-nonexistent-habit-xyz"` | Exit code 2. Stderr contains `"No habit found"` and suggests `"habitify-list"` |
| 3.5 | Run `./habitify-complete "a"` (where `"a"` matches multiple habit names as a substring) | Exit code 2. Stderr contains `"Multiple habits match"`. If only one habit matches, exit code 0 is acceptable |
| 3.6 | Take a habit name with mixed case (e.g., "Meditation") and run `./habitify-complete "meditation" --date 2026-02-04` | Exit code 0. Confirms case-insensitive matching |

## Phase 4: Log Progress (AC4)

| Step | Action | Expected |
|------|--------|----------|
| 4.1 | Run `./habitify-log "<goal-habit-name>" 15 --date 2026-02-01` | Exit code 0. JSON output has `"logged": 15.0` and a `unit` field |
| 4.2 | Inspect the `unit` field from step 4.1 output | The unit matches the habit's configured goal unit (e.g., `"min"`, `"km"`, `"rep"`) |
| 4.3 | Run `./habitify-log "<no-goal-habit-name>" 5` | Exit code 2. Stderr contains `"no numeric goal"` and suggests `"habitify-complete"` |
| 4.4 | Run `env -u HABITIFY_API_KEY ./habitify-log "anything" "lots"` | Exit code 2. Stderr contains `"value must be a number"` |

## Phase 5: Add Notes (AC5)

| Step | Action | Expected |
|------|--------|----------|
| 5.1 | Run `./habitify-note "<habit-name>" "Test note text"` | Exit code 0. JSON output has `"note": "Test note text"` and correct habit name |
| 5.2 | Inspect the `habit` field from step 5.1 output | Matches the resolved habit name, confirming the note was posted to the correct habit |
| 5.3 | Run `./habitify-note "zzz-nonexistent-xyz" "some note"` | Exit code 2. Stderr contains `"No habit found"` and suggests `"habitify-list"` |

## End-to-End: Daily Habit Workflow

**Purpose:** Validate the full agent workflow — listing habits, logging progress, completing a habit, and adding a note — as a single cohesive sequence.

1. Run `./habitify-list` to get today's incomplete habits. Record a goal-based habit name (e.g., "Exercise") and a no-goal habit name (e.g., "Read").
2. Run `./habitify-log "Exercise" 15` to log 15 units of progress. Verify exit 0, JSON shows `logged: 15.0` with correct unit.
3. Run `./habitify-complete "Exercise"` to mark it complete. Verify exit 0, JSON shows `status: "completed"`.
4. Run `./habitify-note "Exercise" "Went for a run today"` to add a note. Verify exit 0, JSON shows the note text.
5. Run `./habitify-list --status all` and verify "Exercise" now appears with status `"completed"`.
6. Run `./habitify-complete "Read"` to mark the no-goal habit complete. Verify exit 0.
7. Run `./habitify-list` and verify both "Exercise" and "Read" are no longer in the incomplete list.

## End-to-End: Error Recovery

**Purpose:** Validate that error messages guide the agent to correct actions.

1. Run `./habitify-complete "nonexistent-habit-12345"`. Verify exit 2 and the error message suggests running `habitify-list`.
2. Follow the suggestion: run `./habitify-list` to get valid habit names.
3. Run `./habitify-log "<no-goal-habit>" 10`. Verify exit 2 and the error suggests using `habitify-complete` instead.
4. Follow the suggestion: run `./habitify-complete "<no-goal-habit>"`. Verify exit 0.

## Traceability

| Acceptance Criterion | Automated Test | Manual Step |
|----------------------|----------------|-------------|
| AC1.1 | — | Phase 1, Step 1.2 |
| AC1.2 | — | Phase 1, Step 1.3 |
| AC1.3 | — | Phase 1, Step 1.4 |
| AC1.4 | — | Phase 1, Step 1.5 |
| AC2.1 | `test_habitify_list.py::test_list_default_returns_incomplete_habits` | Phase 2, Step 2.1 |
| AC2.2 | `test_habitify_list.py::test_list_status_all_includes_completed` | Phase 2, Step 2.2 |
| AC2.3 | `test_habitify_list.py::test_list_specific_date` | Phase 2, Step 2.3 |
| AC2.4 | `test_habitify_list.py::test_list_empty_result_returns_empty_array` | Phase 2, Step 2.4 |
| AC2.5 | `test_habitify_list.py::test_list_missing_api_key_exits_1` | Phase 2, Step 2.5 |
| AC3.1 | `test_habitify_complete.py::test_complete_goal_based_habit` | Phase 3, Step 3.1 |
| AC3.2 | `test_habitify_complete.py::test_complete_no_goal_habit` | Phase 3, Step 3.2 |
| AC3.3 | `test_habitify_complete.py::test_complete_output_json_format` | Phase 3, Step 3.3 |
| AC3.4 | `test_habitify_complete.py::test_complete_unknown_habit_exits_2` | Phase 3, Step 3.4 |
| AC3.5 | `test_habitify_complete.py::test_complete_ambiguous_name_exits_2` | Phase 3, Step 3.5 |
| AC3.6 | `test_habitify_complete.py::test_complete_case_insensitive_match` | Phase 3, Step 3.6 |
| AC4.1 | `test_habitify_log.py::test_log_partial_progress` | Phase 4, Step 4.1 |
| AC4.2 | `test_habitify_log.py::test_log_infers_unit_type` | Phase 4, Step 4.2 |
| AC4.3 | `test_habitify_log.py::test_log_no_goal_habit_exits_2` | Phase 4, Step 4.3 |
| AC4.4 | `test_habitify_log.py::test_log_non_numeric_value_exits_2` | Phase 4, Step 4.4 |
| AC5.1 | `test_habitify_note.py::test_note_posts_and_returns_json` | Phase 5, Step 5.1 |
| AC5.2 | `test_habitify_note.py::test_note_associated_with_correct_habit` | Phase 5, Step 5.2 |
| AC5.3 | `test_habitify_note.py::test_note_unknown_habit_exits_2` | Phase 5, Step 5.3 |
