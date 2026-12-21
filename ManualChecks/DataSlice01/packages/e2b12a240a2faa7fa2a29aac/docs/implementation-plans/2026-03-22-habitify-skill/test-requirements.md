# Habitify Skill — Test Requirements

This document maps each acceptance criterion from the design plan to either an automated test or a human verification procedure.

**Testing approach:** Scripts are standalone executables invoked as subprocesses. Automated tests use pytest and `subprocess.run()` to call scripts directly, asserting on exit codes, stdout JSON, and stderr messages.

**Test file location:** `tests/` directory in the skill root.

---

## AC1: Skill is discoverable and installable

**Category: Human verification**

All AC1 criteria require `lettabot` to be installed and configured, which is an external dependency not available in a standard test environment.

| Criterion | Description | Justification for human verification |
|-----------|-------------|--------------------------------------|
| AC1.1 | Skill directory symlinked into `.skills/` is discovered by `lettabot skills status` | Requires a working lettabot installation with a project that references the skill directory |
| AC1.2 | Skill shows as eligible when `uv` is on PATH and `HABITIFY_API_KEY` is set | Requires lettabot to parse SKILL.md frontmatter and evaluate eligibility |
| AC1.3 | Skill shows as ineligible when `HABITIFY_API_KEY` is not set | Requires lettabot eligibility checking |
| AC1.4 | Skill shows as ineligible when `uv` is not on PATH | Requires lettabot eligibility checking |

### Human verification steps

**Setup:** Symlink the skill directory into a lettabot project's `.skills/` folder:
```bash
ln -s /Users/wsargent/work/habitify-skill /path/to/lettabot-project/.skills/habitify
```

**AC1.1:** Run `lettabot skills status`. Verify "habitify" appears in the output.

**AC1.2:** Ensure `uv` is on PATH and `HABITIFY_API_KEY` is set. Run `lettabot skills status`. Verify the skill shows as eligible.

**AC1.3:** Unset `HABITIFY_API_KEY` (`unset HABITIFY_API_KEY`). Run `lettabot skills status`. Verify the skill shows as ineligible with a "missing env" reason.

**AC1.4:** Temporarily remove `uv` from PATH (`PATH=$(echo "$PATH" | tr ':' '\n' | grep -v uv | tr '\n' ':')`). Run `lettabot skills status`. Verify the skill shows as ineligible with a "missing bin" reason. Restore PATH afterward.

---

## AC2: Agent can list today's habits

| Criterion | Test type | Test file | Description |
|-----------|-----------|-----------|-------------|
| AC2.1 | Integration | `tests/test_habitify_list.py::test_list_default_returns_incomplete_habits` | Invoke `./habitify-list` with no args. Assert exit code 0, stdout parses as JSON array, each element has keys `id`, `name`, `status`, `goal`, `progress`, and status values are only `"none"` or `"in_progress"`. |
| AC2.2 | Integration | `tests/test_habitify_list.py::test_list_status_all_includes_completed` | Invoke `./habitify-list --status all`. Assert exit code 0, stdout JSON array contains at least one entry with status `"completed"` or `"skipped"` (or is a superset of the default incomplete list). |
| AC2.3 | Integration | `tests/test_habitify_list.py::test_list_specific_date` | Invoke `./habitify-list --date 2026-03-01`. Assert exit code 0, stdout parses as valid JSON array (may be empty). |
| AC2.4 | Integration | `tests/test_habitify_list.py::test_list_empty_result_returns_empty_array` | Invoke `./habitify-list --date 2099-01-01`. Assert exit code 0, stdout is exactly `[]` (pretty-printed). |
| AC2.5 | Unit | `tests/test_habitify_list.py::test_list_missing_api_key_exits_1` | Invoke `./habitify-list` with `HABITIFY_API_KEY` unset (pass `env` dict without it). Assert exit code 1, stderr contains `"HABITIFY_API_KEY"`. |

### Notes

- AC2.5 does **not** require a real API key and can run in any environment.
- AC2.1 through AC2.4 require `HABITIFY_API_KEY` to be set with a valid key. These are integration tests that hit the live Habitify API.

---

## AC3: Agent can mark a habit complete

| Criterion | Test type | Test file | Description |
|-----------|-----------|-----------|-------------|
| AC3.1 | Integration | `tests/test_habitify_complete.py::test_complete_goal_based_habit` | Invoke `./habitify-complete "<goal-habit-name>"`. Assert exit code 0, stdout JSON has `"status": "completed"` and correct habit name. Requires a known goal-based habit in the account. |
| AC3.2 | Integration | `tests/test_habitify_complete.py::test_complete_no_goal_habit` | Invoke `./habitify-complete "<no-goal-habit-name>"`. Assert exit code 0, stdout JSON has `"status": "completed"`. Requires a known no-goal habit in the account. |
| AC3.3 | Integration | `tests/test_habitify_complete.py::test_complete_output_json_format` | Invoke `./habitify-complete "<habit-name>"`. Assert stdout JSON contains keys `habit`, `status`, and `date`. Date matches today or the `--date` value. |
| AC3.4 | Integration | `tests/test_habitify_complete.py::test_complete_unknown_habit_exits_2` | Invoke `./habitify-complete "zzz-nonexistent-habit-xyz"`. Assert exit code 2, stderr contains `"No habit found"` and `"habitify-list"`. |
| AC3.5 | Integration | `tests/test_habitify_complete.py::test_complete_ambiguous_name_exits_2` | Invoke `./habitify-complete "a"` (or another substring matching multiple habits). Assert exit code 2, stderr contains `"Multiple habits match"`. |
| AC3.6 | Integration | `tests/test_habitify_complete.py::test_complete_case_insensitive_match` | Invoke `./habitify-complete "<lowercase-habit-name>"` where the real habit has mixed case. Assert exit code 0, confirming case-insensitive matching works. |

### Notes

- All AC3 criteria require a real `HABITIFY_API_KEY` because name resolution calls `GET /habits`.
- AC3.1 and AC3.2 perform **write operations** against the live API. Tests should use `--date` with a past or test date to avoid polluting the current day's data, or the tester should accept that the habit will be marked complete.
- AC3.4 and AC3.5 are read-only (they fail during name resolution before any write occurs).

---

## AC4: Agent can log partial progress

| Criterion | Test type | Test file | Description |
|-----------|-----------|-----------|-------------|
| AC4.1 | Integration | `tests/test_habitify_log.py::test_log_partial_progress` | Invoke `./habitify-log "<goal-habit>" 15`. Assert exit code 0, stdout JSON has `"logged": 15.0` and a `unit` field. |
| AC4.2 | Integration | `tests/test_habitify_log.py::test_log_infers_unit_type` | Invoke `./habitify-log "<goal-habit>" 15`. Assert stdout JSON `unit` field matches the habit's goal unit (e.g., `"min"`). |
| AC4.3 | Integration | `tests/test_habitify_log.py::test_log_no_goal_habit_exits_2` | Invoke `./habitify-log "<no-goal-habit>" 1`. Assert exit code 2, stderr contains `"no numeric goal"` and `"habitify-complete"`. |
| AC4.4 | Unit | `tests/test_habitify_log.py::test_log_non_numeric_value_exits_2` | Invoke `./habitify-log "anything" "lots"`. Assert exit code 2, stderr contains `"value must be a number"`. |

### Notes

- AC4.4 does **not** require a real API key. The numeric validation happens before the API key check in the script, so the test can run without any key set.
- AC4.1, AC4.2, and AC4.3 require `HABITIFY_API_KEY` and hit the live API.
- AC4.1 performs a **write operation** (posts a log entry).

---

## AC5: Agent can add notes

| Criterion | Test type | Test file | Description |
|-----------|-----------|-----------|-------------|
| AC5.1 | Integration | `tests/test_habitify_note.py::test_note_posts_and_returns_json` | Invoke `./habitify-note "<habit-name>" "Test note text"`. Assert exit code 0, stdout JSON has `"note": "Test note text"` and correct habit name. |
| AC5.2 | Integration | `tests/test_habitify_note.py::test_note_associated_with_correct_habit` | Invoke `./habitify-note "<habit-name>" "Test note"`. Assert stdout JSON `habit` field matches the resolved habit name (confirms the note was posted to the right habit ID). |
| AC5.3 | Integration | `tests/test_habitify_note.py::test_note_unknown_habit_exits_2` | Invoke `./habitify-note "zzz-nonexistent-xyz" "some note"`. Assert exit code 2, stderr contains `"No habit found"` and `"habitify-list"`. |

### Notes

- All AC5 criteria require `HABITIFY_API_KEY`.
- AC5.1 performs a **write operation** (posts a note to the API).
- AC5.3 is read-only (fails during name resolution).

---

## Summary

### Tests that can run without a real API key (unit tests)

| Test | Criterion |
|------|-----------|
| `test_list_missing_api_key_exits_1` | AC2.5 |
| `test_log_non_numeric_value_exits_2` | AC4.4 |

These two tests validate argument/environment checking that happens before any API call. They should be run in CI or as a pre-commit check.

### Tests that require a real API key (integration tests)

| Test file | Criteria |
|-----------|----------|
| `tests/test_habitify_list.py` | AC2.1, AC2.2, AC2.3, AC2.4 |
| `tests/test_habitify_complete.py` | AC3.1, AC3.2, AC3.3, AC3.4, AC3.5, AC3.6 |
| `tests/test_habitify_log.py` | AC4.1, AC4.2, AC4.3 |
| `tests/test_habitify_note.py` | AC5.1, AC5.2, AC5.3 |

These tests should be marked with a `@pytest.mark.integration` marker and skipped when `HABITIFY_API_KEY` is not set. Use `pytest.importorskip` or a skip condition:

```python
import os, pytest

pytestmark = pytest.mark.skipif(
    not os.environ.get("HABITIFY_API_KEY"),
    reason="HABITIFY_API_KEY not set — skipping integration tests",
)
```

### Criteria requiring human verification

| Criteria | Reason |
|----------|--------|
| AC1.1, AC1.2, AC1.3, AC1.4 | Require a working lettabot installation to verify skill discovery and eligibility |
