from __future__ import annotations

from collections import Counter
from typing import Any


_ARCHIVE_REQUIRED_FIELDS = [
    "source_name",
    "group",
    "source_url",
    "published_at",
    "fetched_at",
    "content_hash",
    "raw_file_path",
    "status",
]


def validate_archive_metadata(metadata: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for field in _ARCHIVE_REQUIRED_FIELDS:
        value = metadata.get(field)
        if value in (None, ""):
            errors.append(f"missing required field: {field}")
    return errors


def validate_dataset_rows(rows: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    for index, row in enumerate(rows):
        if not row.get("dataset_name"):
            errors.append(f"row {index} missing dataset_name")
        if not row.get("source_name"):
            errors.append(f"row {index} missing source_name")
        if not row.get("source_url"):
            errors.append(f"row {index} missing source_url")
        if not row.get("trade_date"):
            errors.append(f"row {index} missing trade_date")
        if not row.get("row_data"):
            errors.append(f"row {index} has empty row_data")
    return errors


def _get_nested_value(item: dict[str, Any], key_path: str) -> Any:
    current: Any = item
    for part in key_path.split("."):
        if isinstance(current, dict):
            current = current.get(part)
        else:
            return None
    return current


def find_duplicate_rows(
    rows: list[dict[str, Any]],
    *,
    key_fields: list[str],
) -> list[dict[str, Any]]:
    counter: Counter[tuple[Any, ...]] = Counter()
    for row in rows:
        key = tuple(_get_nested_value(row, key_field) for key_field in key_fields)
        counter[key] += 1

    duplicates: list[dict[str, Any]] = []
    for key, count in counter.items():
        if count > 1:
            duplicates.append(
                {
                    "key": dict(zip(key_fields, key)),
                    "count": count,
                }
            )
    return duplicates
