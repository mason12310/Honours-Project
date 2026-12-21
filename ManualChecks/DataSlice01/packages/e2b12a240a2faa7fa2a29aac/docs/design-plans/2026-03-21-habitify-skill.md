# Habitify Lettabot Skill Design

## Summary

This skill integrates the [Habitify](https://habitify.me) habit-tracking app with lettabot, an AI agent framework. It gives a lettabot agent the ability to read a user's habits for the day and take write actions on their behalf: marking habits complete, logging partial progress toward a goal, and attaching notes. The practical use case is an accountability-bot workflow where the agent checks in on the user, sees which habits are outstanding, and updates Habitify as the user reports back.

The skill is implemented as four standalone Python scripts that are directly executable without a separate install step. Each script uses PEP 723 inline metadata and the `uv` package manager to declare its own dependency on the `requests` library, so no virtual environment setup is required. The scripts are placed in the skill root directory, which lettabot prepends to `PATH` at session start, making the commands available to the agent like any other shell command. All write operations accept a human-readable habit name rather than an opaque ID; the scripts perform a case-insensitive substring match against the live API and fail loudly if the name is missing or ambiguous.

## Definition of Done

- A lettabot skill in this repo with a `SKILL.md` (agent instructions) and Python `uv run` scripts for: listing today's habits with status, marking a habit complete (with goal-awareness), logging progress values, and adding notes
- Scripts callable by the agent using habit name search (not IDs)
- A `HABITIFY_API_KEY` env var requirement declared in the skill metadata
- Git repository initialized in this directory
- The skill is self-contained and installable by symlinking/copying the directory into lettabot's `.skills/` folder

## Acceptance Criteria

### habitify-skill.AC1: Skill is discoverable and installable
- **habitify-skill.AC1.1 Success:** Skill directory symlinked into `.skills/` is discovered by `lettabot skills status`
- **habitify-skill.AC1.2 Success:** Skill shows as eligible when `uv` is on PATH and `HABITIFY_API_KEY` is set
- **habitify-skill.AC1.3 Failure:** Skill shows as ineligible (missing env) when `HABITIFY_API_KEY` is not set
- **habitify-skill.AC1.4 Failure:** Skill shows as ineligible (missing bin) when `uv` is not on PATH

### habitify-skill.AC2: Agent can list today's habits
- **habitify-skill.AC2.1 Success:** `habitify-list` returns JSON array of incomplete habits for today by default
- **habitify-skill.AC2.2 Success:** `habitify-list --status all` includes completed and skipped habits
- **habitify-skill.AC2.3 Success:** `habitify-list --date 2026-03-01` returns habits for that specific date
- **habitify-skill.AC2.4 Success:** Empty result returns `[]` (not an error) when all habits are done
- **habitify-skill.AC2.5 Failure:** Missing `HABITIFY_API_KEY` exits 1 with descriptive message

### habitify-skill.AC3: Agent can mark a habit complete
- **habitify-skill.AC3.1 Success:** `habitify-complete "Read Books"` marks a goal-based habit done via logs endpoint
- **habitify-skill.AC3.2 Success:** `habitify-complete "Meditate"` marks a no-goal habit done via status endpoint
- **habitify-skill.AC3.3 Success:** Output JSON confirms habit name, status, and date
- **habitify-skill.AC3.4 Failure:** Unknown habit name exits 2 with message directing user to `habitify-list`
- **habitify-skill.AC3.5 Failure:** Ambiguous name (multiple matches) exits 2 listing all matching names
- **habitify-skill.AC3.6 Edge:** Case-insensitive match — `"read books"` matches `"Read Books"`

### habitify-skill.AC4: Agent can log partial progress
- **habitify-skill.AC4.1 Success:** `habitify-log "Read Books" 15` posts a 15 min log entry and returns JSON
- **habitify-skill.AC4.2 Success:** Unit type is inferred from the habit's goal automatically
- **habitify-skill.AC4.3 Failure:** Habit with no goal exits 2 with message to use `habitify-complete` instead
- **habitify-skill.AC4.4 Failure:** Non-numeric value argument exits 2 with usage error

### habitify-skill.AC5: Agent can add notes
- **habitify-skill.AC5.1 Success:** `habitify-note "Read Books" "Did it on the train"` posts note and returns JSON
- **habitify-skill.AC5.2 Success:** Note is associated with the correct habit ID
- **habitify-skill.AC5.3 Failure:** Unknown habit name exits 2 with helpful message

## Glossary

- **lettabot**: An AI agent framework that manages a set of "skills" — directories of executable scripts the agent can invoke as tools during a session.
- **skill**: In the lettabot ecosystem, a self-contained directory containing a `SKILL.md` manifest and one or more executable scripts. lettabot discovers skills by scanning its `.skills/` folder and prepends the skill directory to `PATH` so its scripts are callable by name.
- **SKILL.md**: The manifest file for a lettabot skill. It declares metadata in a frontmatter block (required binaries, environment variables, install hints) and contains the agent-facing instructions that tell the model how and when to use the skill's commands.
- **Habitify**: A cross-platform habit tracking application with a REST API at `https://api.habitify.me`. Habits can be simple (mark complete) or goal-based (track progress toward a numeric target).
- **goal-based habit**: A Habitify habit that has a numeric target (e.g., "Read 30 min daily"). The API requires these habits to be completed via a log entry, not a direct status update.
- **PEP 723**: A Python standard that allows inline script metadata — specifically dependency declarations — to be embedded in a `# /// script` comment block at the top of a single-file script. This eliminates the need for a separate `pyproject.toml` or `requirements.txt`.
- **uv**: A fast Python package and project manager. In this skill, scripts use `uv run --script` to automatically install declared dependencies and run the script in one step, with no pre-existing virtual environment required.
- **shebang (`#!/usr/bin/env -S uv run --script`)**: The first line of each script that tells the OS to execute the file using `uv run --script`. The `-S` flag to `env` allows passing arguments to the interpreter.
- **`GET /journal`**: The Habitify API endpoint that returns habit entries and their completion status for a given date. Used by `habitify-list`.
- **`PUT /status`**: The Habitify API endpoint for setting a habit's completion status directly. Only valid for habits without a numeric goal.
- **`POST /logs`**: The Habitify API endpoint for posting a progress log entry against a goal-based habit. Used both for partial progress (`habitify-log`) and full completion (`habitify-complete`) when a goal is present.
- **name resolution**: The pattern used by all write-path scripts to translate a human-readable habit name (e.g., `"Read Books"`) into the internal habit ID required by the API, via a case-insensitive substring match against `GET /habits`.
- **write-path**: Scripts that send data to the API (`habitify-complete`, `habitify-log`, `habitify-note`), as opposed to the read-only `habitify-list`.
- **exit codes**: Numeric values a script returns to the shell on exit. This skill uses `0` (success), `1` (API or authentication error), and `2` (usage error or habit not found).
- **idempotency**: A property of an operation meaning it can be called multiple times without compounding side effects. The skill documents that its complete/log operations are *not* idempotent — calling them twice will post two entries.
- **backfilling**: Posting a habit completion or log entry for a past date. Supported via the `--date` flag on all scripts.
- **greenfield**: A project with no prior codebase. Referenced in the Existing Patterns section to indicate no shared utilities were inherited.

## Architecture

Four directly executable Python scripts live in the skill root alongside `SKILL.md`. lettabot prepends the skill directory to `PATH` at session start, making all four commands available to the agent directly.

```
habitify-skill/
├── SKILL.md            # Agent instructions + clawdbot metadata
├── habitify-list       # List habits with status for a date
├── habitify-complete   # Mark a habit done (goal-aware)
├── habitify-log        # Log a specific progress value
├── habitify-note       # Attach a text note to a habit
└── docs/design-plans/2026-03-22-habitify-skill.md
```

Each script follows the same structure:

- Shebang `#!/usr/bin/env -S uv run --script` makes the file directly executable
- PEP 723 `# /// script` inline metadata declares `requests` as the sole dependency
- `HABITIFY_API_KEY` read from environment; missing key exits 1 with a clear message
- Structured JSON to stdout; diagnostic messages to stderr
- Exit codes: `0` success, `1` API/auth error, `2` usage or not-found error

**Habit name resolution (shared across all scripts):**

All write-path scripts accept a habit name argument and resolve it via `GET /habits`, case-insensitive substring match:

- 0 matches → exit 2: `No habit found matching 'X'. Run habitify-list to see habits.`
- 1 match → proceed with that habit's `id`
- 2+ matches → exit 2: `Multiple habits match 'X': [name1, name2]. Be more specific.`

**API base URL:** `https://api.habitify.me`
**Auth:** `Authorization: {HABITIFY_API_KEY}` header on every request

### Script contracts

**`habitify-list [--date YYYY-MM-DD] [--status incomplete|complete|all]`**

Uses `GET /journal?target_date=&order_by=status`. Defaults: today, incomplete.
- `incomplete` = API status `none` or `in_progress`
- `complete` = API status `completed` or `skipped`

Output:
```json
[
  {"id": "...", "name": "Read Books", "status": "none",        "goal": "30 min daily", "progress": null},
  {"id": "...", "name": "Exercise",   "status": "in_progress", "goal": "1 rep daily",  "progress": "0/1 rep"}
]
```

**`habitify-complete <habit-name> [--date YYYY-MM-DD]`**

1. Resolve habit by name
2. If `goal` is null → `PUT /status/:id` `{"status":"completed","target_date":date}`
3. If `goal` present → `POST /logs/:id` `{"value":goal.value,"unit_type":goal.unit_type,"target_date":date}`

Output: `{"habit":"Read Books","status":"completed","date":"2026-03-22"}`

**`habitify-log <habit-name> <value> [--date YYYY-MM-DD]`**

Requires habit to have a goal; exits 2 if not.
`POST /logs/:id` `{"value":value,"unit_type":goal.unit_type,"target_date":date}`

Output: `{"habit":"Read Books","logged":15,"unit":"min","date":"2026-03-22"}`

**`habitify-note <habit-name> <text> [--date YYYY-MM-DD]`**

`POST /notes/:id` `{"created":ISO-datetime,"content":text}`

Output: `{"habit":"Read Books","note":"Did it on the train","date":"2026-03-22"}`

## Existing Patterns

This is a greenfield repository. No existing scripts or shared utilities were found. The design introduces:

- PEP 723 inline-dependency Python scripts as lettabot skill executables — a pattern used by skills in the lettabot ecosystem
- One script per command (no subcommands), matching how lettabot's bundled skills work

## Implementation Phases

<!-- START_PHASE_1 -->
### Phase 1: Repository bootstrap + SKILL.md

**Goal:** Initialize the git repository and create the skill manifest so `lettabot skills status` can discover the skill.

**Components:**
- `git init` in `/Users/wsargent/work/habitify-skill`
- `.gitignore` ignoring common Python and OS artifacts
- `SKILL.md` with frontmatter declaring `name=habitify`, `requires.bins=[uv]`, `requires.env=[HABITIFY_API_KEY]`, `install=[{kind:brew,formula:uv}]`, and agent-facing instructions covering the accountability bot workflow

**Dependencies:** None

**Done when:** `git status` shows a clean initial commit; `lettabot skills status` (from a lettabot project that references this directory) shows the skill as eligible when `HABITIFY_API_KEY` is set and `uv` is on PATH
<!-- END_PHASE_1 -->

<!-- START_PHASE_2 -->
### Phase 2: `habitify-list` script

**Goal:** Give the agent a read-only view of today's habits so it can decide which ones to nag about.

**Components:**
- `habitify-list` executable in skill root — calls `GET /journal`, filters by status, outputs JSON array

**Dependencies:** Phase 1 (git repo, `HABITIFY_API_KEY` pattern established)

**Done when:** `habitify-list` returns a valid JSON array for a real API key; `habitify-list --status all` includes completed habits; missing `HABITIFY_API_KEY` exits 1 with a descriptive error
<!-- END_PHASE_2 -->

<!-- START_PHASE_3 -->
### Phase 3: `habitify-complete` script

**Goal:** Let the agent (or user) mark a habit done with a single command, regardless of whether the habit has a goal.

**Components:**
- `habitify-complete` executable — resolves habit by name, branches on goal presence, calls either `PUT /status` or `POST /logs`

**Dependencies:** Phase 2 (name resolution pattern, API auth pattern)

**Done when:** `habitify-complete "Read Books"` marks a goal-based habit completed via logs endpoint; `habitify-complete "Meditate"` marks a no-goal habit completed via status endpoint; ambiguous names exit 2 listing matches; unknown names exit 2 with helpful message
<!-- END_PHASE_3 -->

<!-- START_PHASE_4 -->
### Phase 4: `habitify-log` and `habitify-note` scripts

**Goal:** Complete the write-path surface so the agent can log partial progress and attach notes.

**Components:**
- `habitify-log` executable — logs a numeric value against a goal-based habit
- `habitify-note` executable — posts a text note to a habit

**Dependencies:** Phase 3 (name resolution pattern established and tested)

**Done when:** `habitify-log "Read Books" 15` posts a 15 min log entry; `habitify-log` on a no-goal habit exits 2; `habitify-note "Read Books" "Did it on commute"` posts a note and returns JSON confirmation
<!-- END_PHASE_4 -->

## Additional Considerations

**Goal-aware completion:** The Habitify API enforces a constraint: `PUT /status` (mark complete) only works for habits without goals. Habits with goals must be completed by posting a log entry equal to the goal value. `habitify-complete` handles this branching transparently so the agent never needs to know the distinction.

**Idempotency:** Calling `habitify-complete` on an already-completed habit will post a duplicate log or status update. The API does not error on this. The scripts do not add deduplication logic — the agent should check `habitify-list` before completing if it needs to avoid duplicates.

**Date handling:** All scripts default to today's date in `YYYY-MM-DD` format (local time). The `--date` flag overrides this for backfilling missed entries.
