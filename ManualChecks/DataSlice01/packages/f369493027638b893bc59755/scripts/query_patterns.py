#!/usr/bin/env python3
"""Query TeXample pattern indexes and local templates."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INDEXES = [
    ROOT / "references" / "texample_pattern_index.jsonl",
    ROOT / "references" / "texample_full_index.jsonl",
]
TEMPLATE_DIR = ROOT / "templates"


def terms(text: str) -> set[str]:
    return {item for item in re.split(r"[^A-Za-z0-9\u4e00-\u9fff]+", text.lower()) if item}


def load_rows(paths: list[Path]) -> list[dict]:
    rows = []
    for path in paths:
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                row["_index"] = path.name
                rows.append(row)
    return rows


def template_hints() -> list[dict]:
    rows = []
    for path in sorted(TEMPLATE_DIR.glob("*.tex")):
        rows.append(
            {
                "title": path.stem.replace("_", " "),
                "slug": path.stem,
                "url": str(path.relative_to(ROOT)),
                "category": "local_template",
                "_index": "templates",
            }
        )
    return rows


def score(row: dict, query_terms: set[str]) -> int:
    text = " ".join(
        str(row.get(key, ""))
        for key in ["title", "slug", "category", "url"]
    )
    text += " " + " ".join(str(item) for item in row.get("tags", []))
    if "pattern" in row:
        text += " " + json.dumps(row["pattern"], ensure_ascii=False)
    row_terms = terms(text)
    value = len(query_terms & row_terms)
    if row.get("_index") == "templates" and value:
        value += 3
    if row.get("_index") == "texample_pattern_index.jsonl" and value:
        value += 1
    return value


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("query")
    parser.add_argument("--top-k", type=int, default=8)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    query_terms = terms(args.query)
    rows = load_rows(DEFAULT_INDEXES) + template_hints()
    ranked = sorted(
        ((score(row, query_terms), row) for row in rows),
        key=lambda item: (-item[0], item[1].get("title", "")),
    )
    results = [row for score_value, row in ranked if score_value > 0][: args.top_k]
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for row in results:
            print(f"[{row['_index']}] {row.get('title')} | {row.get('category')} | {row.get('url')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
