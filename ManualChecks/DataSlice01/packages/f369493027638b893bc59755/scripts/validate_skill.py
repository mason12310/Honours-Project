#!/usr/bin/env python3
"""Validate the TikZ constraint harness skill folder."""

from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from pathlib import Path


REQUIRED = [
    "SKILL.md",
    "references/workflows.md",
    "references/agent_roles.md",
    "references/error_taxonomy_repair.md",
    "references/template_catalog.md",
    "references/texample_pattern_index.jsonl",
    "scripts/query_patterns.py",
]


def validate_jsonl(path: Path) -> int:
    count = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            json.loads(line)
            count += 1
    return count


def compile_template(path: Path) -> bool:
    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = Path(tmp)
        tex_path = tmpdir / path.name
        tex_path.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
        result = subprocess.run(
            ["xelatex", "-interaction=nonstopmode", "-halt-on-error", tex_path.name],
            cwd=tmpdir,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
            timeout=60,
        )
        if result.returncode != 0:
            print(f"template compile failed: {path}")
            print(result.stdout[-1200:])
            return False
    return True


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("skill_dir", type=Path)
    parser.add_argument("--compile-templates", action="store_true")
    args = parser.parse_args()

    skill_dir = args.skill_dir.resolve()
    missing = [item for item in REQUIRED if not (skill_dir / item).exists()]
    if missing:
        raise SystemExit(f"missing required files: {missing}")

    pattern_count = validate_jsonl(skill_dir / "references" / "texample_pattern_index.jsonl")
    full_index = skill_dir / "references" / "texample_full_index.jsonl"
    full_count = validate_jsonl(full_index) if full_index.exists() else 0
    template_files = sorted((skill_dir / "templates").glob("*.tex"))
    if len(template_files) < 8:
        raise SystemExit(f"expected at least 8 templates, found {len(template_files)}")
    if args.compile_templates:
        for path in template_files:
            if not compile_template(path):
                raise SystemExit(1)
    print(
        json.dumps(
            {
                "ok": True,
                "pattern_count": pattern_count,
                "full_index_count": full_count,
                "template_count": len(template_files),
                "compiled_templates": args.compile_templates,
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
