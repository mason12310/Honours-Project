"""Tests for habitify-note script."""
import json
import os
import subprocess

import pytest

SCRIPT_PATH = "/Users/wsargent/work/habitify-skill/habitify-note"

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


class TestHabitifyNote:
    """Test cases for habitify-note script."""

    def test_note_posts_and_returns_json(self):
        """AC5.1: Post a note and return JSON with note text and habit name."""
        habits = _get_test_habits()
        if not habits:
            pytest.skip("No habits found in test account")

        habit_name = habits[0]["name"]
        test_note = "Test note text"

        result = subprocess.run(
            [SCRIPT_PATH, habit_name, test_note],
            capture_output=True,
            text=True,
            timeout=10,
        )

        assert result.returncode == 0, f"Script failed: {result.stderr}"

        data = json.loads(result.stdout)
        assert data["note"] == test_note, \
            f"Note text should be in output: expected {test_note}, got {data.get('note')}"
        assert "habit" in data, "Output missing 'habit' field"
        assert data["habit"] == habit_name, \
            f"Habit name should match: expected {habit_name}, got {data['habit']}"

    def test_note_associated_with_correct_habit(self):
        """AC5.2: Note is posted to the correct habit (verified by resolved habit name)."""
        habits = _get_test_habits()
        if not habits:
            pytest.skip("No habits found in test account")

        habit_name = habits[0]["name"]
        test_note = "Test note"

        result = subprocess.run(
            [SCRIPT_PATH, habit_name, test_note],
            capture_output=True,
            text=True,
            timeout=10,
        )

        assert result.returncode == 0, f"Script failed: {result.stderr}"

        data = json.loads(result.stdout)
        # The 'habit' field in the response confirms the note was posted to the right ID
        assert data["habit"] == habit_name, \
            f"Note should be associated with {habit_name}, confirmed by resolved name in response"

    def test_note_unknown_habit_exits_2(self):
        """AC5.3: Unknown habit exits with code 2 and helpful message."""
        result = subprocess.run(
            [SCRIPT_PATH, "zzz-nonexistent-xyz", "some note"],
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
