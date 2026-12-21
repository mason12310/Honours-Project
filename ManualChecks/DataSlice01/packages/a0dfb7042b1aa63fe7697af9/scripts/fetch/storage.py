from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


_SAFE_CHARS_RE = re.compile(r"[^A-Za-z0-9._-]+")


@dataclass(frozen=True)
class ArchiveResult:
    raw_file_path: Path
    metadata_path: Path
    metadata: dict[str, Any]


def _safe_name(value: str) -> str:
    cleaned = _SAFE_CHARS_RE.sub("-", value.strip())
    cleaned = cleaned.strip("-._")
    return cleaned or "artifact"


def _normalize_extension(extension: str) -> str:
    if not extension:
        return ".bin"
    if extension.startswith("."):
        return extension
    return f".{extension}"


def _normalize_published_at(published_at: str | None) -> str:
    if published_at:
        return published_at
    return datetime.now(timezone.utc).date().isoformat()


def archive_raw_payload(
    *,
    root: Path,
    group: str,
    source_name: str,
    artifact_name: str,
    payload: bytes,
    source_url: str,
    published_at: str | None = None,
    extension: str = ".bin",
    content_type: str | None = None,
    trust_tier: str | None = None,
    status: str = "raw",
    extra_metadata: dict[str, Any] | None = None,
) -> ArchiveResult:
    normalized_date = _normalize_published_at(published_at)
    normalized_extension = _normalize_extension(extension)
    safe_group = _safe_name(group)
    safe_source = _safe_name(source_name)
    safe_artifact = _safe_name(artifact_name)
    payload_hash = hashlib.sha256(payload).hexdigest()

    target_dir = root / safe_group / safe_source / normalized_date
    target_dir.mkdir(parents=True, exist_ok=True)

    filename = f"{safe_artifact}-{payload_hash[:8]}{normalized_extension}"
    raw_file_path = target_dir / filename
    metadata_path = target_dir / f"{safe_artifact}-{payload_hash[:8]}.json"

    raw_file_path.write_bytes(payload)

    metadata: dict[str, Any] = {
        "group": safe_group,
        "source_name": safe_source,
        "artifact_name": safe_artifact,
        "source_url": source_url,
        "published_at": normalized_date,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "content_hash": payload_hash,
        "content_type": content_type,
        "status": status,
        "trust_tier": trust_tier,
        "raw_file_path": str(raw_file_path),
    }
    if extra_metadata:
        metadata.update(extra_metadata)

    metadata_path.write_text(
        json.dumps(metadata, ensure_ascii=True, indent=2, sort_keys=True) + "\n"
    )

    return ArchiveResult(
        raw_file_path=raw_file_path,
        metadata_path=metadata_path,
        metadata=metadata,
    )
