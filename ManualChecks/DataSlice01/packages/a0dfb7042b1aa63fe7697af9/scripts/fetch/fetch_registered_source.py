from __future__ import annotations

import argparse
import sys
from pathlib import Path

SKILL_SCRIPTS_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = SKILL_SCRIPTS_ROOT.parents[2]

if __package__ in (None, ""):
    sys.path.append(str(SKILL_SCRIPTS_ROOT))
    from fetch.fetch_public_url import fetch_url
    from fetch.source_registry import get_source_spec, list_sources
    from fetch.storage import archive_raw_payload
else:
    from .fetch_public_url import fetch_url
    from .source_registry import get_source_spec, list_sources
    from .storage import archive_raw_payload


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Fetch and archive a registered public source."
    )
    parser.add_argument("source_name", nargs="?")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--published-at")
    parser.add_argument("--timeout", type=int, default=30)
    parser.add_argument(
        "--output-root",
        type=Path,
        default=REPO_ROOT / "data" / "raw",
    )
    args = parser.parse_args()

    if args.list:
        for spec in list_sources():
            print(f"{spec.name}\t{spec.group}\t{spec.url}")
        return 0

    if not args.source_name:
        parser.error("source_name is required unless --list is used")

    spec = get_source_spec(args.source_name)
    payload, content_type = fetch_url(spec.url, timeout=args.timeout)
    archived = archive_raw_payload(
        root=args.output_root,
        group=spec.group,
        source_name=spec.name,
        artifact_name=spec.artifact_name,
        payload=payload,
        source_url=spec.url,
        published_at=args.published_at,
        extension=spec.default_extension,
        content_type=content_type,
        trust_tier=spec.trust_tier,
        status="raw",
        extra_metadata={
            "fetch_mode": spec.fetch_mode,
            "description": spec.description,
        },
    )
    print(archived.raw_file_path)
    print(archived.metadata_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
