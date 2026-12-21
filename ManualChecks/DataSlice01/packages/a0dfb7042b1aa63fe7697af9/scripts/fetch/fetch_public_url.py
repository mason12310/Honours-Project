from __future__ import annotations

import argparse
import sys
import urllib.request
from pathlib import Path

SKILL_SCRIPTS_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = SKILL_SCRIPTS_ROOT.parents[2]

if __package__ in (None, ""):
    sys.path.append(str(SKILL_SCRIPTS_ROOT))
    from fetch.storage import archive_raw_payload
else:
    from .storage import archive_raw_payload


def fetch_url(url: str, timeout: int = 30) -> tuple[bytes, str | None]:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "finresearcher-public-fetch/0.1",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = response.read()
        content_type = response.headers.get("Content-Type")
    return payload, content_type


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Fetch a public URL and archive the raw response with metadata."
    )
    parser.add_argument("url")
    parser.add_argument("--group", required=True)
    parser.add_argument("--source-name", required=True)
    parser.add_argument("--artifact-name", required=True)
    parser.add_argument("--published-at")
    parser.add_argument("--extension", default=".html")
    parser.add_argument("--trust-tier", default="A")
    parser.add_argument("--timeout", type=int, default=30)
    parser.add_argument(
        "--output-root",
        type=Path,
        default=REPO_ROOT / "data" / "raw",
    )
    args = parser.parse_args()

    payload, content_type = fetch_url(args.url, timeout=args.timeout)
    archived = archive_raw_payload(
        root=args.output_root,
        group=args.group,
        source_name=args.source_name,
        artifact_name=args.artifact_name,
        payload=payload,
        source_url=args.url,
        published_at=args.published_at,
        extension=args.extension,
        content_type=content_type,
        trust_tier=args.trust_tier,
        status="raw",
    )
    print(archived.raw_file_path)
    print(archived.metadata_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
