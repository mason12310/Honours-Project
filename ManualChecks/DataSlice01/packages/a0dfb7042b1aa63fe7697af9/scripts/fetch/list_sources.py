from __future__ import annotations

import sys
from pathlib import Path

SKILL_SCRIPTS_ROOT = Path(__file__).resolve().parents[1]

if __package__ in (None, ""):
    sys.path.append(str(SKILL_SCRIPTS_ROOT))
    from fetch.source_registry import list_sources
else:
    from .source_registry import list_sources


def main() -> int:
    for spec in list_sources():
        print(f"{spec.name}\t{spec.group}\t{spec.url}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
