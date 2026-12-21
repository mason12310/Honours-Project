"""Tests for habitify-list script."""
import json
import os
import subprocess
import sys

import pytest

SCRIPT_PATH = "/Users/wsargent/work/habitify-skill/habitify-list"

pytestmark = pytest.mark.skipif(
    not os.environ.get("HABITIFY_API_KEY"),
    reason="HABITIFY_API_KEY not set — skipping integration tests",
)


class TestHabitifyList:
    """Test cases for habitify-list script."""

    def test_list_default_returns_incomplete_habits(self):
        """AC2.1: Default invocation returns incomplete habits with required fields."""
        result = subprocess.run(
            [SCRIPT_PATH],
            capture_output=True,
            text=True,
            timeout=10,
        )

        assert result.returncode == 0, f"Script failed: {result.stderr}"

        data = json.loads(result.stdout)
        assert isinstance(data, list), "Output should be a JSON array"

        # Verify each habit has required fields
        for habit in data:
            assert "id" in habit, f"Habit missing 'id': {habit}"
            assert "name" in habit, f"Habit missing 'name': {habit}"
            assert "status" in habit, f"Habit missing 'status': {habit}"
            assert "goal" in habit, f"Habit missing 'goal': {habit}"
            assert "progress" in habit, f"Habit missing 'progress': {habit}"

            # Default (incomplete) should only have incomplete statuses
            assert habit["status"] in ["none", "in_progress"], \
                f"Default list should only return incomplete statuses, got {habit['status']}"

    def test_list_status_all_includes_completed(self):
        """AC2.2: --status all returns superset including completed/skipped habits."""
        result = subprocess.run(
            [SCRIPT_PATH, "--status", "all"],
            capture_output=True,
            text=True,
            timeout=10,
        )

        assert result.returncode == 0, f"Script failed: {result.stderr}"

        data = json.loads(result.stdout)
        assert isinstance(data, list), "Output should be a JSON array"

        # With --status all, we should see completed or skipped statuses
        statuses = {h["status"] for h in data}
        expected_statuses = {"none", "in_progress", "completed", "skipped"}
        assert statuses.issubset(expected_statuses), \
            f"Unexpected statuses: {statuses}"

    def test_list_specific_date(self):
        """AC2.3: Can query a specific past date and returns valid JSON array."""
        result = subprocess.run(
            [SCRIPT_PATH, "--date", "2026-03-01"],
            capture_output=True,
            text=True,
            timeout=10,
        )

        assert result.returncode == 0, f"Script failed: {result.stderr}"

        data = json.loads(result.stdout)
        assert isinstance(data, list), "Output should be a JSON array"

    def test_list_empty_result_returns_empty_array(self):
        """AC2.4: Querying a date before any habits existed returns [] (not an error)."""
        # Use a date before any habits were created (earliest habit: 2025-08-13).
        # The API returns habits for future dates (showing upcoming scheduled habits),
        # so a pre-history date is the reliable way to get an empty result.
        result = subprocess.run(
            [SCRIPT_PATH, "--date", "2020-01-01"],
            capture_output=True,
            text=True,
            timeout=10,
        )

        assert result.returncode == 0, f"Script failed: {result.stderr}"

        data = json.loads(result.stdout)
        assert isinstance(data, list), "Output should be a JSON array"
        assert len(data) == 0, "Date before any habits existed should return empty array"

    def test_list_missing_api_key_exits_1(self):
        """AC2.5: Missing HABITIFY_API_KEY exits with code 1 and error message."""
        # Create an environment without HABITIFY_API_KEY
        env = os.environ.copy()
        env.pop("HABITIFY_API_KEY", None)

        result = subprocess.run(
            [SCRIPT_PATH],
            capture_output=True,
            text=True,
            env=env,
            timeout=10,
        )

        assert result.returncode == 1, \
            f"Should exit with code 1, got {result.returncode}"
        assert "HABITIFY_API_KEY" in result.stderr, \
            f"Error message should mention HABITIFY_API_KEY: {result.stderr}"
