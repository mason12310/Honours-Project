# Habitify Skill Implementation Plan

**Goal:** Bootstrap the git repository and create the SKILL.md manifest so lettabot can discover and load the habitify skill.

**Architecture:** Single SKILL.md file with YAML frontmatter declaring required binaries and env vars, followed by agent-facing instructions. The .gitignore covers standard Python and macOS artifacts. The write-path scripts (phases 3-4) each embed a copy of the `resolve_habit` helper rather than sharing a module — this is intentional per the lettabot "one script per command, no shared modules" convention, keeping each script independently executable.

**Tech Stack:** Shell (git), YAML (frontmatter), Markdown (agent instructions)

**Scope:** 4 phases from original design (phases 1-4)

**Codebase verified:** 2026-03-22

---

## Acceptance Criteria Coverage

This phase implements and tests:

### habitify-skill.AC1: Skill is discoverable and installable
- **habitify-skill.AC1.1 Success:** Skill directory symlinked into `.skills/` is discovered by `lettabot skills status`
- **habitify-skill.AC1.2 Success:** Skill shows as eligible when `uv` is on PATH and `HABITIFY_API_KEY` is set
- **habitify-skill.AC1.3 Failure:** Skill shows as ineligible (missing env) when `HABITIFY_API_KEY` is not set
- **habitify-skill.AC1.4 Failure:** Skill shows as ineligible (missing bin) when `uv` is not on PATH

---

<!-- START_SUBCOMPONENT_A (tasks 1-3) -->

<!-- START_TASK_1 -->
### Task 1: Initialize git repository

**Verifies:** None (infrastructure task)

**Files:** None

**Step 1: Check if git is already initialized**

```bash
git status
```

- If output starts with `On branch` — git is already initialized. Skip to Task 2.
- If output is `fatal: not a git repository` — proceed with Step 2.

**Step 2: Initialize (only if not already initialized)**

```bash
git init
git checkout -b main
```

Expected: `Initialized empty Git repository in .git/`
<!-- END_TASK_1 -->

<!-- START_TASK_2 -->
### Task 2: Create .gitignore

**Verifies:** None (infrastructure task)

**Files:**
- Create: `.gitignore`

**Step 1: Create the file**

Create `/Users/wsargent/work/habitify-skill/.gitignore` with this content:

```
# Python
__pycache__/
*.py[cod]
*.pyo
*.egg
*.egg-info/
dist/
build/
.eggs/
.venv/
venv/
.uv/

# macOS
.DS_Store
.AppleDouble
.LSOverride

# Editor
.idea/
.vscode/
*.swp
*.swo
*~

# Environment
.env
.env.local
```

**Step 2: Verify**

Run: `git status`
Expected: `.gitignore` appears as an untracked file

**Step 3: Commit**

```bash
git add .gitignore
git commit -m "chore: add .gitignore"
```
<!-- END_TASK_2 -->

<!-- START_TASK_3 -->
### Task 3: Create SKILL.md

**Verifies:** habitify-skill.AC1.1, habitify-skill.AC1.2, habitify-skill.AC1.3, habitify-skill.AC1.4

**Files:**
- Create: `SKILL.md`

**Step 1: Create the file**

Create `/Users/wsargent/work/habitify-skill/SKILL.md` with this content:

```markdown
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
```

**Step 2: Verify**

Run: `cat SKILL.md`
Expected: File prints with frontmatter block at top, `name: habitify`, `requires:` section listing `uv` and `HABITIFY_API_KEY`.

**Step 3: Commit**

```bash
git add SKILL.md
git commit -m "feat: add SKILL.md manifest and agent instructions"
```

**Step 4: Verify git log**

Run: `git log --oneline`
Expected: At least two commits visible — a `.gitignore` commit and a `SKILL.md` commit. If the repository had a prior commit (e.g., `docs: add habitify-skill design plan`), three commits will be visible. Either is correct.
<!-- END_TASK_3 -->

<!-- END_SUBCOMPONENT_A -->
