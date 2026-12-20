# Habitify Skill

Last verified: 2026-03-22

## Tech Stack
- Language: Python 3.11+
- Runner: `uv run --script` (inline PEP 723 dependencies)
- Dependency: `requests`
- No build step, no virtualenv, no requirements.txt

## Commands
- `./habitify-list` - List habits for today
- `./habitify-complete <name>` - Mark a habit done
- `./habitify-log <name> <value>` - Log partial progress
- `./habitify-note <name> <text>` - Attach a note
- All commands accept `--date YYYY-MM-DD` for backfilling

## Project Structure
- `SKILL.md` - Agent-facing manifest (name, description, requirements)
- `habitify-list` - Read-only: queries journal endpoint
- `habitify-complete` - Write: marks habit done (goal-aware)
- `habitify-log` - Write: logs partial numeric progress
- `habitify-note` - Write: attaches text note to habit

## Contracts
- **Environment**: All scripts require `HABITIFY_API_KEY` env var
- **API base**: `https://api.habitify.me` (hardcoded)
- **Output**: JSON to stdout, errors to stderr
- **Exit codes**: 0 = success, 1 = infrastructure error (no key, network, API failure), 2 = user error (ambiguous name, no match, invalid input)
- **Name matching**: Write commands resolve habits by case-insensitive substring; exit 2 if zero or multiple matches
- **Null-name guard**: `resolve_habit()` skips habits with null names (Habitify API known behavior)

## Key Decisions
- Self-contained scripts: Each duplicates `resolve_habit()` rather than sharing a module. Keeps each script independently executable with no local imports.
- uv inline scripts: No virtualenv management; `uv run --script` handles dependency resolution per-invocation.
- SKILL.md as manifest: Follows Claude skill protocol for discoverability by AI agents.

## Invariants
- Write commands are NOT idempotent -- calling twice posts duplicate entries
- `habitify-log` rejects habits without a numeric goal (exit 2)
- `habitify-complete` auto-detects goal vs no-goal habits and uses the correct API endpoint (logs vs status)

## Boundaries
- Safe to edit: Any script file
- Do not edit: `SKILL.md` command signatures without updating all affected scripts
