from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SKILL_SCRIPTS_ROOT = Path(__file__).resolve().parents[1]

if __package__ in (None, ""):
    sys.path.append(str(SKILL_SCRIPTS_ROOT))
    from verify.datasets import (
        find_duplicate_rows,
        validate_archive_metadata,
        validate_dataset_rows,
    )
else:
    from .datasets import (
        find_duplicate_rows,
        validate_archive_metadata,
        validate_dataset_rows,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate archived metadata or parsed dataset JSON files."
    )
    parser.add_argument("mode", choices=["archive_metadata", "dataset_rows"])
    parser.add_argument("input_path", type=Path)
    parser.add_argument("--duplicate-key", action="append", default=[])
    args = parser.parse_args()

    payload = json.loads(args.input_path.read_text())
    errors: list[str]

    if args.mode == "archive_metadata":
        if not isinstance(payload, dict):
            print("archive_metadata expects a JSON object")
            return 1
        errors = validate_archive_metadata(payload)
    else:
        if isinstance(payload, dict):
            rows = payload.get("rows", [])
        else:
            rows = payload
        if not isinstance(rows, list):
            print("dataset_rows expects a JSON list or an object containing rows")
            return 1
        errors = validate_dataset_rows(rows)
        if args.duplicate_key:
            duplicates = find_duplicate_rows(rows, key_fields=args.duplicate_key)
            for duplicate in duplicates:
                errors.append(
                    f"duplicate rows found for key {duplicate['key']}: {duplicate['count']}"
                )

    if errors:
        for error in errors:
            print(error)
        return 1

    print("OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
