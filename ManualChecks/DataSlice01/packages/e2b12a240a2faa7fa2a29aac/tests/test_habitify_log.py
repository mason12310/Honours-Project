"""Tests for habitify-log script."""
import json
import os
import subprocess

import pytest

SCRIPT_PATH = "/Users/wsargent/work/habitify-skill/habitify-log"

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


class TestHabitifyLog:
    """Test cases for habitify-log script."""

    def test_log_partial_progress(self):
        """AC4.1: Log partial progress and return logged value."""
        habit_name = _find_goal_habit()
        if not habit_name:
            pytest.skip("No goal-based habit found in test account")

        result = subprocess.run(
            [SCRIPT_PATH, habit_name, "15", "--date", "2026-02-01"],
            capture_output=True,
            text=True,
            timeout=10,
        )

        assert result.returncode == 0, f"Script failed: {result.stderr}"

        data = json.loads(result.stdout)
        assert "logged" in data, "Output missing 'logged' field"
        assert data["logged"] == 15.0, \
            f"Logged value should be 15.0, got {data['logged']}"
        assert "unit" in data, "Output missing 'unit' field"

    def test_log_infers_unit_type(self):
        """AC4.2: Unit field matches the habit's goal unit."""
        habit_name = _find_goal_habit()
        if not habit_name:
            pytest.skip("No goal-based habit found in test account")

        result = subprocess.run(
            [SCRIPT_PATH, habit_name, "20", "--date", "2026-02-02"],
            capture_output=True,
            text=True,
            timeout=10,
        )

        assert result.returncode == 0, f"Script failed: {result.stderr}"

        data = json.loads(result.stdout)
        # Unit should be a non-empty string representing the goal's unit
        assert isinstance(data["unit"], str), \
            f"Unit should be a string, got {type(data['unit'])}"
        assert len(data["unit"]) > 0, "Unit should not be empty"

    def test_log_no_goal_habit_exits_2(self):
        """AC4.3: Logging to a no-goal habit exits with code 2 and helpful message."""
        habit_name = _find_no_goal_habit()
        if not habit_name:
            pytest.skip("No no-goal habit found in test account")

        result = subprocess.run(
            [SCRIPT_PATH, habit_name, "5"],
            capture_output=True,
            text=True,
            timeout=10,
        )

        assert result.returncode == 2, \
            f"Should exit with code 2 for no-goal habit, got {result.returncode}"
        assert "no numeric goal" in result.stderr.lower(), \
            f"Error should mention 'no numeric goal': {result.stderr}"
        assert "habitify-complete" in result.stderr, \
            f"Error should suggest habitify-complete: {result.stderr}"

    def test_log_non_numeric_value_exits_2(self):
        """AC4.4: Non-numeric value exits with code 2 and validation message."""
        # Create an environment without HABITIFY_API_KEY to test validation before API call
        env = os.environ.copy()
        env.pop("HABITIFY_API_KEY", None)

        result = subprocess.run(
            [SCRIPT_PATH, "anything", "lots"],
            capture_output=True,
            text=True,
            env=env,
            timeout=10,
        )

        assert result.returncode == 2, \
            f"Should exit with code 2 for non-numeric value, got {result.returncode}"
        assert "value must be a number" in result.stderr, \
            f"Error should mention 'value must be a number': {result.stderr}"
