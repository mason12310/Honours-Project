"""Tests for habitify-complete script."""
import json
import os
import subprocess

import pytest

SCRIPT_PATH = "/Users/wsargent/work/habitify-skill/habitify-complete"

pytestmark = pytest.mark.skipif(
    not os.environ.get("HABITIFY_API_KEY"),
    reason="HABITIFY_API_KEY not set — skipping integration tests",
)


def _get_test_habits():
    """Helper: Get list of habits to identify test data."""
    result = subprocess.run(
        ["/Users/wsargent/work/habitify-skill/habitify-list"],
        capture_output=True,
        text=True,
        timeout=10,
    )
    if result.returncode == 0:
        return json.loads(result.stdout)
    return []


def _find_goal_habit():
    """Helper: Find a goal-based habit for testing."""
    habits = _get_test_habits()
    for h in habits:
        if h.get("goal"):
            return h["name"]
    return None


def _find_no_goal_habit():
    """Helper: Find a no-goal habit for testing."""
    habits = _get_test_habits()
    for h in habits:
        if not h.get("goal"):
            return h["name"]
    return None


class TestHabitifyComplete:
    """Test cases for habitify-complete script."""

    def test_complete_goal_based_habit(self):
        """AC3.1: Complete a goal-based habit and return completed status."""
        habit_name = _find_goal_habit()
        if not habit_name:
            pytest.skip("No goal-based habit found in test account")

        result = subprocess.run(
            [SCRIPT_PATH, habit_name, "--date", "2026-02-01"],
            capture_output=True,
            text=True,
            timeout=10,
        )

        assert result.returncode == 0, f"Script failed: {result.stderr}"

        data = json.loads(result.stdout)
        assert data["status"] == "completed", \
            f"Habit should be marked completed, got {data['status']}"
        assert data["habit"] == habit_name, \
            f"Habit name mismatch: expected {habit_name}, got {data['habit']}"

    def test_complete_no_goal_habit(self):
        """AC3.2: Complete a no-goal habit and return completed status."""
        habit_name = _find_no_goal_habit()
        if not habit_name:
            pytest.skip("No no-goal habit found in test account")

        result = subprocess.run(
            [SCRIPT_PATH, habit_name, "--date", "2026-02-02"],
            capture_output=True,
            text=True,
            timeout=10,
        )

        assert result.returncode == 0, f"Script failed: {result.stderr}"

        data = json.loads(result.stdout)
        assert data["status"] == "completed", \
            f"Habit should be marked completed, got {data['status']}"

    def test_complete_output_json_format(self):
        """AC3.3: Output contains habit, status, and date fields."""
        habit_name = _find_goal_habit()
        if not habit_name:
            pytest.skip("No goal-based habit found in test account")

        test_date = "2026-02-03"
        result = subprocess.run(
            [SCRIPT_PATH, habit_name, "--date", test_date],
            capture_output=True,
            text=True,
            timeout=10,
        )

        assert result.returncode == 0, f"Script failed: {result.stderr}"

        data = json.loads(result.stdout)
        assert "habit" in data, "Output missing 'habit' field"
        assert "status" in data, "Output missing 'status' field"
        assert "date" in data, "Output missing 'date' field"
        assert data["date"] == test_date or data["date"].startswith(test_date), \
            f"Date should match requested date, got {data['date']}"

    def test_complete_unknown_habit_exits_2(self):
        """AC3.4: Unknown habit name exits with code 2 and helpful message."""
        result = subprocess.run(
            [SCRIPT_PATH, "zzz-nonexistent-habit-xyz"],
            capture_output=True,
            text=True,
            timeout=10,
        )

        assert result.returncode == 2, \
            f"Should exit with code 2, got {result.returncode}"
        assert "No habit found" in result.stderr, \
            f"Error should mention 'No habit found': {result.stderr}"
        assert "habitify-list" in result.stderr, \
            f"Error should suggest using habitify-list: {result.stderr}"

    def test_complete_ambiguous_name_exits_2(self):
        """AC3.5: Ambiguous name (substring matching multiple habits) exits 2."""
        # Try to match with a single letter that might match multiple habits
        result = subprocess.run(
            [SCRIPT_PATH, "a"],
            capture_output=True,
            text=True,
            timeout=10,
        )

        # This test may pass (if 'a' doesn't match multiple habits) or exit 2
        # We'll check that if it exits 2, the message is appropriate
        if result.returncode == 2:
            assert "Multiple habits match" in result.stderr, \
                f"Ambiguous match should mention multiple habits: {result.stderr}"
        else:
            # If it didn't exit with 2, the name must have been resolved
            # (meaning 'a' uniquely matched one habit)
            assert result.returncode == 0, \
                f"If not exiting 2 for ambiguity, should succeed: {result.stderr}"

    def test_complete_case_insensitive_match(self):
        """AC3.6: Case-insensitive matching works."""
        habits = _get_test_habits()
        if not habits:
            pytest.skip("No habits found in test account")

        # Take the first habit and try lowercase matching
        habit_name = habits[0]["name"]
        lowercase_name = habit_name.lower()

        result = subprocess.run(
            [SCRIPT_PATH, lowercase_name, "--date", "2026-02-04"],
            capture_output=True,
            text=True,
            timeout=10,
        )

        assert result.returncode == 0, \
            f"Case-insensitive matching should work: {result.stderr}"

        data = json.loads(result.stdout)
        assert data["status"] == "completed", \
            f"Should complete successfully with lowercase match"
