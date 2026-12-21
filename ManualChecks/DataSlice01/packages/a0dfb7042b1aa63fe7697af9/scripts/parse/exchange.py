from __future__ import annotations

from typing import Any

from .html_utils import parse_html_document


def parse_warehouse_receipt_html(
    html_text: str,
    *,
    source_name: str,
    source_url: str,
    trade_date: str | None = None,
) -> dict[str, Any]:
    document = parse_html_document(html_text, base_url=source_url)
    rows: list[dict[str, Any]] = []

    global_row_index = 0
    for table_index, table in enumerate(document["tables"]):
        headers = table["headers"] or []
        for row in table["rows"]:
            if not any(cell for cell in row):
                continue

            row_data: dict[str, str] = {}
            for col_index, value in enumerate(row):
                key = headers[col_index] if col_index < len(headers) and headers[col_index] else f"col_{col_index + 1}"
                row_data[key] = value

            rows.append(
                {
                    "dataset_name": "warehouse_receipt_daily",
                    "source_name": source_name,
                    "source_url": source_url,
                    "trade_date": trade_date,
                    "table_index": table_index,
                    "row_index": global_row_index,
                    "row_data": row_data,
                }
            )
            global_row_index += 1

    return {
        "title": document["title"],
        "dataset_name": "warehouse_receipt_daily",
        "tables": document["tables"],
        "rows": rows,
    }
