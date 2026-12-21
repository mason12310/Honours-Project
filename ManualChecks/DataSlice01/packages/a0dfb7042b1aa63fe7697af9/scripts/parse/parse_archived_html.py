from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SKILL_SCRIPTS_ROOT = Path(__file__).resolve().parents[1]

if __package__ in (None, ""):
    sys.path.append(str(SKILL_SCRIPTS_ROOT))
    from parse.exchange import parse_warehouse_receipt_html
    from parse.reports import parse_report_page
else:
    from .exchange import parse_warehouse_receipt_html
    from .reports import parse_report_page


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Parse an archived HTML file into structured JSON."
    )
    parser.add_argument("parser_type", choices=["warehouse_receipt", "report_page"])
    parser.add_argument("input_path", type=Path)
    parser.add_argument("--source-name", required=True)
    parser.add_argument("--source-url", required=True)
    parser.add_argument("--trade-date")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    html_text = args.input_path.read_text()
    if args.parser_type == "warehouse_receipt":
        parsed = parse_warehouse_receipt_html(
            html_text,
            source_name=args.source_name,
            source_url=args.source_url,
            trade_date=args.trade_date,
        )
    else:
        parsed = parse_report_page(
            html_text,
            source_name=args.source_name,
            source_url=args.source_url,
        )

    output_text = json.dumps(parsed, ensure_ascii=True, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(output_text)
    else:
        print(output_text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
