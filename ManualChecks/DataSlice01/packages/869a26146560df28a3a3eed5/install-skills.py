# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml>=6.0"]
# ///
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
SKILLS_DIR = REPO_ROOT / "skills"
MANIFEST = Path(__file__).resolve().parent / "skills.yaml"
HOME = Path.home()
GLOBAL_SKILLS_DIR = HOME / ".agents" / "skills"
CLAUDE_SKILLS_DIR = HOME / ".claude" / "skills"
SKILL_LOCK = HOME / ".agents" / ".skill-lock.json"


class ValidationError(RuntimeError):
    pass


class CommandError(RuntimeError):
    def __init__(self, command: list[str], stdout: str, stderr: str) -> None:
        self.command = command
        self.stdout = stdout
        self.stderr = stderr
        details = stderr.strip() or stdout.strip()
        super().__init__(details or f"command failed: {' '.join(command)}")


class InstallKind(str, Enum):
    SYMLINK = "symlink"
    DIRECTORY = "directory"
    LOCKFILE = "lockfile"
    OTHER = "other"


@dataclass(frozen=True)
class CuratedSkill:
    selector: str
    name: str


@dataclass(frozen=True)
class CuratedRepo:
    repo: str
    url: str
    skills: list[CuratedSkill]


@dataclass(frozen=True)
class Manifest:
    install_flags: list[str]
    owned: list[str]
    curated: list[CuratedRepo]

    def managed_skill_names(self) -> set[str]:
        names = set(self.owned)
        for repo in self.curated:
            names.update(skill.name for skill in repo.skills)
        return names


@dataclass(frozen=True)
class InstalledSkill:
    name: str
    path: Path
    install_kind: InstallKind
    managed: bool
    notes: str = ""


@dataclass(frozen=True)
class SkillSnapshot:
    exists: bool
    directory_hash: str | None
    lock_hash: str | None
    source_hash: str | None = None


@dataclass(frozen=True)
class SkillOutcome:
    name: str
    status: str


@dataclass(frozen=True)
class InstallBatch:
    label: str
    skill_names: list[str]
    command: list[str]
    source_hashes: dict[str, str | None]


@dataclass(frozen=True)
class BatchOutcome:
    label: str
    outcomes: list[SkillOutcome]


@dataclass(frozen=True)
class AuditSummary:
    managed_count: int
    installed_count: int
    missing: list[str]
    removal_candidates: list[InstalledSkill]
    symlink_drift: list[str]


def warn(message: str) -> None:
    print(f"warning: {message}", file=sys.stderr)


def print_command(command: list[str]) -> None:
    print("→", " ".join(command))


def run(
    command: list[str],
    *,
    dry_run: bool = False,
    cwd: Path | None = None,
    capture_output: bool = False,
) -> tuple[str, str]:
    if dry_run:
        print_command(command)
        return "", ""

    completed = subprocess.run(
        command,
        cwd=cwd,
        stdout=subprocess.PIPE if capture_output else None,
        stderr=subprocess.PIPE if capture_output else None,
        text=True if capture_output else None,
    )
    if completed.returncode != 0:
        raise CommandError(
            command,
            completed.stdout or "",
            completed.stderr or "",
        )
    return completed.stdout or "", completed.stderr or ""


def parse_curated_skill(entry: str | dict[str, str]) -> CuratedSkill:
    if isinstance(entry, str):
        return CuratedSkill(selector=entry, name=entry)
    return CuratedSkill(
        selector=str(entry["selector"]),
        name=str(entry.get("name", entry["selector"])),
    )


def load_manifest() -> Manifest:
    if not MANIFEST.is_file():
        raise ValidationError(f"manifest not found: {MANIFEST}")

    data = yaml.safe_load(MANIFEST.read_text()) or {}
    install_flags = str(data.get("install_flags", "-g -y")).split()
    owned = list(data.get("owned", []))
    curated = [
        CuratedRepo(
            repo=str(item["repo"]),
            url=str(item["url"]),
            skills=[parse_curated_skill(entry) for entry in item.get("skills", [])],
        )
        for item in data.get("curated", [])
    ]
    return Manifest(install_flags=install_flags, owned=owned, curated=curated)


def discover_local_owned_skills() -> list[str]:
    names: list[str] = []
    for child in sorted(SKILLS_DIR.iterdir()):
        if child.is_dir() and (child / "SKILL.md").is_file():
            names.append(child.name)
    return names


def validate_owned(manifest: Manifest) -> None:
    local_owned = discover_local_owned_skills()
    manifest_owned = sorted(manifest.owned)

    missing_locally = sorted(set(manifest_owned) - set(local_owned))
    missing_in_manifest = sorted(set(local_owned) - set(manifest_owned))

    if missing_locally:
        raise ValidationError(
            "owned skills listed in skills.yaml but missing locally: " + ", ".join(missing_locally)
        )
    if missing_in_manifest:
        raise ValidationError(
            "local skills under skills/ missing from skills.yaml: " + ", ".join(missing_in_manifest)
        )


def ensure_repo_checkout() -> None:
    """Fail fast if run from the installed skill copy instead of the repo checkout.

    When invoked via the installed copy, __file__ resolves through the symlink
    into ~/.agents/skills/manage-skills, so SKILLS_DIR points at the flat
    installed tree (owned + curated together) rather than the repo's owned-only
    skills/. validate_owned would then misreport every curated skill as "missing
    from skills.yaml". Detect that and print clear guidance instead.
    """
    installed_roots = {GLOBAL_SKILLS_DIR.resolve(), CLAUDE_SKILLS_DIR.resolve()}
    if SKILLS_DIR.resolve() in installed_roots:
        raise ValidationError(
            "install-skills.py must run from the agent-skills repo checkout, not the "
            f"installed skill copy (resolved skills dir: {SKILLS_DIR}). "
            "cd into your clone and re-run, e.g. "
            "`cd ~/Developer/agent-skills/skills/manage-skills && uv run install-skills.py <command>`."
        )


def clone_repo(url: str) -> Path:
    temp_dir = Path(tempfile.mkdtemp(prefix="manage-skills-"))
    repo_dir = temp_dir / "repo"
    try:
        subprocess.run(
            ["git", "clone", "--depth", "1", url, str(repo_dir)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except subprocess.CalledProcessError as error:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise ValidationError(f"could not clone curated repo {url}: {error}") from error
    return temp_dir


def read_skill_name(skill_file: Path) -> str | None:
    for line in skill_file.read_text(errors="ignore").splitlines()[:20]:
        if line.startswith("name:"):
            return line.split(":", 1)[1].strip().strip('"')
    return None


def find_repo_skills(repo_root: Path) -> dict[str, str]:
    skills: dict[str, str] = {}
    ignored_dirs = {".git", "node_modules", ".venv", "venv", "dist", "__pycache__"}

    for current_root, dirnames, filenames in os.walk(repo_root):
        current_path = Path(current_root)
        depth = len(current_path.relative_to(repo_root).parts)
        dirnames[:] = [name for name in dirnames if name not in ignored_dirs]
        if depth > 4:
            dirnames[:] = []
            continue
        if "SKILL.md" in filenames:
            selector = current_path.name
            name = read_skill_name(current_path / "SKILL.md") or selector
            skills[selector] = name

    return skills


def validate_curated(manifest: Manifest) -> None:
    seen_names: set[str] = set(manifest.owned)
    for repo in manifest.curated:
        overlap = seen_names.intersection(skill.name for skill in repo.skills)
        if overlap:
            raise ValidationError(
                f"duplicate skill names across manifest entries: {', '.join(sorted(overlap))}"
            )
        seen_names.update(skill.name for skill in repo.skills)

        temp_dir = clone_repo(repo.url)
        try:
            available = find_repo_skills(temp_dir / "repo")
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

        missing_selectors = sorted(skill.selector for skill in repo.skills if skill.selector not in available)
        if missing_selectors:
            raise ValidationError(
                f"curated repo {repo.repo} is missing expected selectors: {', '.join(missing_selectors)}"
            )

        mismatched_names = sorted(
            f"{skill.selector}->{skill.name} (upstream: {available[skill.selector]})"
            for skill in repo.skills
            if available.get(skill.selector) != skill.name
        )
        if mismatched_names:
            raise ValidationError(
                f"curated repo {repo.repo} has selector/name mismatches: {', '.join(mismatched_names)}"
            )


def validate_manifest(manifest: Manifest) -> None:
    validate_owned(manifest)
    validate_curated(manifest)


def ensure_claude_skills_dir() -> bool:
    try:
        CLAUDE_SKILLS_DIR.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        warn(f"could not create {CLAUDE_SKILLS_DIR}: {error}")
        return False
    return True


def is_correct_symlink(target: Path, source: Path) -> bool:
    if not target.is_symlink():
        return False
    try:
        return target.resolve() == source.resolve()
    except OSError:
        return False


def replace_with_symlink(target: Path, source: Path) -> None:
    if target.exists() and not target.is_symlink():
        if target.is_dir():
            raise IsADirectoryError(f"{target} is a directory")
        target.unlink()
    elif target.is_symlink():
        target.unlink()
    target.symlink_to(source)


def ensure_claude_symlink(skill_name: str) -> None:
    source = GLOBAL_SKILLS_DIR / skill_name
    target = CLAUDE_SKILLS_DIR / skill_name

    if not source.exists():
        warn(f"skill missing from {GLOBAL_SKILLS_DIR}: {skill_name}")
        return
    if not ensure_claude_skills_dir():
        return
    if is_correct_symlink(target, source):
        return

    try:
        replace_with_symlink(target, source)
    except OSError as error:
        warn(f"could not link {target} -> {source}: {error}")


def ensure_claude_symlinks(skill_names: set[str]) -> None:
    for skill_name in sorted(skill_names):
        ensure_claude_symlink(skill_name)


def build_agent_flags(agents: list[str]) -> list[str]:
    flags: list[str] = []
    for agent in agents:
        flags += ["-a", agent]
    return flags


def stable_hash_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def stable_hash_json(data: object) -> str:
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    return stable_hash_bytes(encoded)


def hash_directory(path: Path) -> str | None:
    if not path.exists():
        return None

    digest = hashlib.sha256()
    ignored_dirs = {".git", "__pycache__"}
    ignored_files = {".DS_Store"}

    if path.is_file():
        digest.update(path.name.encode())
        digest.update(path.read_bytes())
        return digest.hexdigest()

    for current_root, dirnames, filenames in os.walk(path):
        current_path = Path(current_root)
        dirnames[:] = sorted(name for name in dirnames if name not in ignored_dirs)
        filenames = sorted(name for name in filenames if name not in ignored_files)

        for dirname in dirnames:
            relative = (current_path / dirname).relative_to(path)
            digest.update(f"dir:{relative.as_posix()}".encode())

        for filename in filenames:
            file_path = current_path / filename
            relative = file_path.relative_to(path)
            digest.update(f"file:{relative.as_posix()}".encode())
            if file_path.is_symlink():
                digest.update(f"symlink:{os.readlink(file_path)}".encode())
            else:
                digest.update(file_path.read_bytes())

    return digest.hexdigest()


def source_hashes_for_owned_skills(skill_names: list[str]) -> dict[str, str | None]:
    return {name: hash_directory(SKILLS_DIR / name) for name in skill_names}


def normalized_lock_entry(entry: dict) -> dict:
    return {
        key: value
        for key, value in entry.items()
        if key not in {"installedAt", "updatedAt"}
    }


def skill_lock_entries() -> dict[str, dict]:
    data = load_skill_lock()
    skills = data.get("skills", {})
    if not isinstance(skills, dict):
        return {}
    return {name: normalized_lock_entry(entry) for name, entry in skills.items() if isinstance(entry, dict)}


def snapshot_skills(skill_names: list[str], *, source_hashes: dict[str, str | None] | None = None) -> dict[str, SkillSnapshot]:
    lock_entries = skill_lock_entries()
    snapshots: dict[str, SkillSnapshot] = {}

    for name in skill_names:
        path = GLOBAL_SKILLS_DIR / name
        exists = path.exists() or path.is_symlink()
        directory_hash = hash_directory(path) if exists else None
        lock_entry = lock_entries.get(name)
        lock_hash = stable_hash_json(lock_entry) if lock_entry is not None else None
        source_hash = None if source_hashes is None else source_hashes.get(name)
        snapshots[name] = SkillSnapshot(
            exists=exists,
            directory_hash=directory_hash,
            lock_hash=lock_hash,
            source_hash=source_hash,
        )

    return snapshots


def classify_outcomes(before: dict[str, SkillSnapshot], after: dict[str, SkillSnapshot]) -> list[SkillOutcome]:
    outcomes: list[SkillOutcome] = []

    for name in sorted(after):
        previous = before[name]
        current = after[name]
        if not previous.exists and current.exists:
            status = "new"
        elif previous.exists and current.exists and previous != current:
            status = "updated"
        else:
            status = "unchanged"
        outcomes.append(SkillOutcome(name=name, status=status))

    return outcomes


def outcome_counts(outcomes: list[SkillOutcome]) -> dict[str, int]:
    counts = {"new": 0, "updated": 0, "unchanged": 0}
    for outcome in outcomes:
        counts[outcome.status] += 1
    return counts


def total_outcome_counts(batches: list[BatchOutcome]) -> dict[str, int]:
    counts = {"new": 0, "updated": 0, "unchanged": 0}
    for batch in batches:
        for status, count in outcome_counts(batch.outcomes).items():
            counts[status] += count
    return counts


def print_outcome_status(batches: list[BatchOutcome], marker: str, status: str) -> None:
    counts = total_outcome_counts(batches)
    if counts[status] == 0:
        return

    print(f"  {marker} {counts[status]} {status}")
    if status == "unchanged":
        return

    for batch in batches:
        names = sorted(outcome.name for outcome in batch.outcomes if outcome.status == status)
        if not names:
            continue
        print(f"    {marker} {batch.label}")
        for name in names:
            print(f"      - {name}")


def print_command_failure(batch: InstallBatch, error: CommandError) -> None:
    print(f"{batch.label}: failed")
    print_command(error.command)
    if error.stdout.strip():
        print(error.stdout.rstrip())
    if error.stderr.strip():
        print(error.stderr.rstrip(), file=sys.stderr)


def build_install_batches(manifest: Manifest, agents: list[str]) -> list[InstallBatch]:
    batches: list[InstallBatch] = []
    agent_flags = build_agent_flags(agents)

    if manifest.owned:
        command = ["npx", "skills", "add", str(REPO_ROOT)]
        for skill_name in manifest.owned:
            command += ["-s", skill_name]
        command += manifest.install_flags + agent_flags
        batches.append(
            InstallBatch(
                label="williamw/agent-skills (local)",
                skill_names=list(manifest.owned),
                command=command,
                source_hashes=source_hashes_for_owned_skills(manifest.owned),
            )
        )

    for repo in manifest.curated:
        command = ["npx", "skills", "add", repo.repo]
        skill_names = [skill.name for skill in repo.skills]
        for skill_name in skill_names:
            command += ["-s", skill_name]
        command += manifest.install_flags + agent_flags
        batches.append(
            InstallBatch(
                label=repo.repo,
                skill_names=skill_names,
                command=command,
                source_hashes={},
            )
        )

    return batches


def managed_install(manifest: Manifest, agents: list[str], *, dry_run: bool = False) -> list[BatchOutcome]:
    batches = build_install_batches(manifest, agents)
    batch_outcomes: list[BatchOutcome] = []

    for batch in batches:
        if dry_run:
            print(f"  · dry-run: {' '.join(batch.command)}")
            continue

        before = snapshot_skills(batch.skill_names, source_hashes=batch.source_hashes)
        try:
            run(batch.command, capture_output=True)
        except CommandError as error:
            print_command_failure(batch, error)
            raise
        after = snapshot_skills(batch.skill_names, source_hashes=batch.source_hashes)
        batch_outcomes.append(
            BatchOutcome(
                label=batch.label,
                outcomes=classify_outcomes(before, after),
            )
        )

    if not dry_run:
        ensure_claude_symlinks(manifest.managed_skill_names())

    return batch_outcomes


def installed_skill_entries() -> list[Path]:
    if not GLOBAL_SKILLS_DIR.is_dir():
        return []
    return sorted((child for child in GLOBAL_SKILLS_DIR.iterdir() if child.exists()), key=lambda path: path.name.lower())


def load_skill_lock() -> dict:
    if not SKILL_LOCK.is_file():
        return {}
    try:
        data = json.loads(SKILL_LOCK.read_text())
    except json.JSONDecodeError:
        warn(f"could not parse skill lock: {SKILL_LOCK}")
        return {}
    if not isinstance(data, dict):
        return {}
    return data


def write_skill_lock(data: dict) -> None:
    SKILL_LOCK.parent.mkdir(parents=True, exist_ok=True)
    SKILL_LOCK.write_text(json.dumps(data, indent=2) + "\n")


def read_skill_lock() -> set[str]:
    data = load_skill_lock()
    skills = data.get("skills", {})
    if not isinstance(skills, dict):
        return set()
    return set(skills)


def detect_install_kind(path: Path, lock_names: set[str]) -> InstallKind:
    if path.is_symlink():
        return InstallKind.SYMLINK
    if path.name in lock_names:
        return InstallKind.LOCKFILE
    if path.is_dir():
        return InstallKind.DIRECTORY
    return InstallKind.OTHER


def classify_installed_skills(manifest: Manifest) -> list[InstalledSkill]:
    managed_names = manifest.managed_skill_names()
    lock_names = read_skill_lock()

    skills: list[InstalledSkill] = []
    for path in installed_skill_entries():
        name = path.name
        install_kind = detect_install_kind(path, lock_names)
        notes = ""
        if install_kind == InstallKind.LOCKFILE:
            notes = "Installed by the skills CLI lockfile."
        elif install_kind == InstallKind.SYMLINK:
            notes = f"Symlink target: {path.resolve()}"
        elif install_kind == InstallKind.DIRECTORY:
            notes = "Plain installed directory."
        else:
            notes = "Unexpected install entry type."

        skills.append(
            InstalledSkill(
                name=name,
                path=path,
                install_kind=install_kind,
                managed=name in managed_names,
                notes=notes,
            )
        )

    return skills


def claude_symlink_drift(managed_skills: set[str]) -> list[str]:
    drifted: list[str] = []
    for skill_name in sorted(managed_skills):
        source = GLOBAL_SKILLS_DIR / skill_name
        target = CLAUDE_SKILLS_DIR / skill_name
        if not source.exists():
            drifted.append(skill_name)
            continue
        if not target.exists() or not is_correct_symlink(target, source):
            drifted.append(skill_name)
    return drifted


def format_install_kind(install_kind: InstallKind) -> str:
    return install_kind.value.replace("_", "-")


def print_missing_managed_skills(missing: list[str]) -> None:
    if not missing:
        print("missing managed installs: none")
        return

    print("missing managed installs:")
    for name in missing:
        print(f"  - {name}: run `manage-skills install` or `manage-skills sync`")


def print_removal_candidates(removal_candidates: list[InstalledSkill]) -> None:
    if not removal_candidates:
        print("removal candidates: none")
        return

    print("removal candidates (installed globally but no longer in the curated pack):")
    for skill in removal_candidates:
        print(
            f"  - {skill.name} [{format_install_kind(skill.install_kind)}]: remove from ~/.agents/skills and ~/.claude/skills"
        )


def print_managed_install_kinds(managed_installed: list[InstalledSkill]) -> None:
    kind_counts: dict[InstallKind, int] = {kind: 0 for kind in InstallKind}
    for skill in managed_installed:
        kind_counts[skill.install_kind] += 1

    print("managed install kinds:")
    for kind in InstallKind:
        print(f"  - {format_install_kind(kind)}: {kind_counts[kind]}")


def audit_summary(manifest: Manifest) -> AuditSummary:
    managed_names = manifest.managed_skill_names()
    classified = classify_installed_skills(manifest)
    installed_names = {skill.name for skill in classified}

    return AuditSummary(
        managed_count=len(managed_names),
        installed_count=len(classified),
        missing=sorted(managed_names - installed_names),
        removal_candidates=[skill for skill in classified if not skill.managed],
        symlink_drift=claude_symlink_drift(managed_names),
    )


def print_audit_counts(summary: AuditSummary) -> None:
    print(f"  ✓ {summary.managed_count} managed, {summary.installed_count} installed")


def print_audit_health(summary: AuditSummary) -> None:
    if summary.symlink_drift:
        print(f"  ⚠ Claude symlink drift: {len(summary.symlink_drift)}")
        for name in summary.symlink_drift:
            print(f"    - {name}: run `manage-skills sync`")
    else:
        print("  ✓ Claude symlinks OK")

    if not summary.missing and not summary.removal_candidates:
        print("  ✓ No missing installs or removals")
        return

    if summary.missing:
        print(f"  ⚠ Missing managed installs: {len(summary.missing)}")
        for name in summary.missing:
            print(f"    - {name}: run `manage-skills install` or `manage-skills sync`")

    if summary.removal_candidates:
        print(f"  ⚠ Removal candidates: {len(summary.removal_candidates)}")
        for skill in summary.removal_candidates:
            print(f"    - {skill.name} [{format_install_kind(skill.install_kind)}]")


def print_audit_summary(summary: AuditSummary) -> None:
    print_audit_counts(summary)
    print_audit_health(summary)


def print_install_summary(batch_outcomes: list[BatchOutcome]) -> None:
    if not batch_outcomes:
        return
    print_outcome_status(batch_outcomes, "+", "new")
    print_outcome_status(batch_outcomes, "↑", "updated")
    print_outcome_status(batch_outcomes, "·", "unchanged")


def audit(manifest: Manifest) -> int:
    print("🧩 Syncing skills")
    print_audit_summary(audit_summary(manifest))
    return 0


def remove_skill_path(path: Path, *, dry_run: bool = False) -> None:
    if not path.exists() and not path.is_symlink():
        return
    print(f"remove {path}")
    if dry_run:
        return
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    else:
        path.unlink()


def remove_lock_entries(skill_names: set[str], *, dry_run: bool = False) -> None:
    data = load_skill_lock()
    skills = data.get("skills")
    if not isinstance(skills, dict):
        return

    removed = sorted(name for name in skill_names if name in skills)
    for name in removed:
        print(f"remove {name} from {SKILL_LOCK}")
    if dry_run or not removed:
        return

    for name in removed:
        skills.pop(name, None)
    write_skill_lock(data)


def prune_skills(manifest: Manifest, skill_names: list[str], *, dry_run: bool = False) -> int:
    classified = classify_installed_skills(manifest)
    installed_by_name = {skill.name: skill for skill in classified}
    managed_names = manifest.managed_skill_names()

    names_to_prune = set(skill_names)
    if not names_to_prune:
        names_to_prune = {skill.name for skill in classified if not skill.managed}

    managed_requested = sorted(names_to_prune.intersection(managed_names))
    if managed_requested:
        raise ValidationError("refusing to prune managed skills: " + ", ".join(managed_requested))

    for name in sorted(names_to_prune):
        skill = installed_by_name.get(name)
        if skill is not None:
            remove_skill_path(skill.path, dry_run=dry_run)
        remove_skill_path(CLAUDE_SKILLS_DIR / name, dry_run=dry_run)

    remove_lock_entries(names_to_prune, dry_run=dry_run)
    return audit(manifest)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Install, sync, and audit the curated skill pack")
    subparsers = parser.add_subparsers(dest="command", required=True)

    for name in ("install", "sync", "audit"):
        subparser = subparsers.add_parser(name)
        subparser.add_argument("--agent", action="append", default=[], metavar="AGENT")
        subparser.add_argument("--dry-run", action="store_true")

    prune_parser = subparsers.add_parser("prune")
    prune_parser.add_argument("--skill", action="append", default=[], metavar="SKILL")
    prune_parser.add_argument("--dry-run", action="store_true")

    return parser.parse_args()


def main() -> int:
    args = parse_args()
    ensure_repo_checkout()
    manifest = load_manifest()
    validate_manifest(manifest)

    if args.command == "audit":
        return audit(manifest)
    if args.command == "install":
        print("🧩 Syncing skills")
        print_install_summary(managed_install(manifest, args.agent, dry_run=args.dry_run))
        return 0
    if args.command == "sync":
        print("🧩 Syncing skills")
        batch_outcomes = managed_install(manifest, args.agent, dry_run=args.dry_run)
        if not args.dry_run:
            summary = audit_summary(manifest)
            print_audit_counts(summary)
            print_install_summary(batch_outcomes)
            print_audit_health(summary)
        return 0
    if args.command == "prune":
        return prune_skills(manifest, args.skill, dry_run=args.dry_run)

    raise AssertionError(f"unknown command: {args.command}")


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (CommandError, ValidationError) as error:
        print(error, file=sys.stderr)
        raise SystemExit(1) from None
