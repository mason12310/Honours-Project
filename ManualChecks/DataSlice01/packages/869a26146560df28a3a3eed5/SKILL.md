---
name: manage-skills
description: Use when the user asks to install, sync, update, audit, repair, or edit the curated skill pack, including skill content changes, installed-copy updates, or missing-skill fixes.
---

# Manage Skills

Maintenance skill for the curated global skill pack.

`favorite-skills` owns runtime routing and workflow docs.
`manage-skills` owns install, sync, update, and audit.

## Scope

Manage:
- owned skills from this repo's `skills/*`
- curated third-party skills listed in `skills.yaml`

If pack membership changes, review and update `favorite-skills` before considering the change complete.

## Manifest

Canonical manifest:
- `skills/manage-skills/skills.yaml`

Model:
- `owned`: flat list of local skills from this repo
- `curated`: third-party skills grouped by upstream repo
- curated entries may use `selector` + `name` when the upstream folder name differs from the installed skill name
- this manifest is the source of truth; no separate clone-mapping config

This manifest is strict.

## Validation rules

Fail fast before install or sync if any of these are false:
- every listed `owned` skill exists locally under `skills/<name>/`
- every local skill under `skills/` appears in `owned`
- every curated repo entry names real skills upstream

If a skill disappears from `skills.yaml`, treat it as a removal candidate.
Recommend removal, but ask before removing.

## Diagnostics

`manage-skills` is the only skill-pack maintenance tool. It should also explain why reality differs from the curated pack.

Audit should classify installed skills by useful problem categories:
- managed vs unmanaged
- symlink vs plain directory vs lockfile install
- missing managed installs
- Claude symlink drift

Use those diagnostics to explain how to get back to the curated-pack end state without reviving the old generic source-clone worldview.

## Operations

Run the helper from this directory with `uv`:

```bash
uv run install-skills.py audit --agent cursor
uv run install-skills.py install --agent cursor
uv run install-skills.py sync --agent cursor
uv run install-skills.py prune --skill old-skill-name
```

Use `--agent cursor` for managed installs. The helper installs the real files under `~/.agents/skills` and then links Claude Code skill folders from `~/.claude/skills` back to `~/.agents/skills`. Do not pass `--agent claude-code` for this managed pack unless you intentionally want the upstream `skills` CLI to manage Claude Code files directly instead of the symlink model.

### audit

Report:
- manifest problems
- managed install kinds
- missing managed installs
- unmanaged installed skills that are removal candidates
- Claude symlink drift

### install

Install the managed pack without assuming prior state.

### sync

Validate, then reinstall/resync managed skills and report removal candidates.

### prune

Validate, then remove unmanaged installed skills and their Claude links. With no `--skill` flags, remove every current removal candidate. With one or more `--skill` flags, remove only those unmanaged skills. Prune also removes matching entries from the skills CLI lockfile.

Never prune managed skills. If a managed skill should disappear, remove it from `skills.yaml`, sync/audit, then prune it after it appears as a removal candidate.

## Install mechanics

- owned skills install globally from this repo
- curated skills install globally from their GitHub repos via `npx skills`
- pass `--agent cursor` for the managed pack so `npx skills` writes the real installed copies under `~/.agents/skills`
- after a successful managed install, the helper runs `ensure_claude_symlinks(...)` so Claude Code reads the same skill files via symlinks from `~/.claude/skills`

## Installed copy mechanics

Claude Code skill folders should be symlinks into `~/.agents/skills` for this managed pack.
Before editing both `~/.claude/skills/<skill>` and `~/.agents/skills/<skill>`, check with `ls -ld` or compare resolved paths. If they are the same file, one edit is enough.

## Dotfiles relationship

Dotfiles bootstraps the repo clone and invokes this helper during initial `install.sh` via chezmoi's `run_once_after_install-agent-tooling.sh.tmpl`.
Broad `python3 sync.py` runs also invoke the same helper.
Skill policy lives here, not in dotfiles: dotfiles should not separately install local skills with broad `npx skills add --all` calls.
If bootstrap paths or helper paths change, flag dotfiles follow-up explicitly.
