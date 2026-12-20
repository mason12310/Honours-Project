from __future__ import annotations

from typing import Any

from .html_utils import parse_html_document


_DOWNLOADABLE_SUFFIXES = (".pdf", ".xls", ".xlsx", ".csv")


def parse_report_page(
    html_text: str,
    *,
    source_name: str,
    source_url: str,
) -> dict[str, Any]:
    document = parse_html_document(html_text, base_url=source_url)
    downloadable_links = [
        link
        for link in document["links"]
        if link["url"].lower().endswith(_DOWNLOADABLE_SUFFIXES)
    ]
    return {
        "title": document["title"],
        "source_name": source_name,
        "source_url": source_url,
        "links": document["links"],
        "downloadable_links": downloadable_links,
    }
