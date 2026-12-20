from __future__ import annotations

from html.parser import HTMLParser
from typing import Any
from urllib.parse import urljoin


class _DocumentParser(HTMLParser):
    def __init__(self, base_url: str | None = None) -> None:
        super().__init__()
        self.base_url = base_url
        self.title_chunks: list[str] = []
        self.in_title = False

        self.current_link_href: str | None = None
        self.current_link_text: list[str] = []
        self.links: list[dict[str, str]] = []

        self.in_table = False
        self.in_row = False
        self.current_table: dict[str, Any] | None = None
        self.tables: list[dict[str, Any]] = []

        self.current_row: list[str] = []
        self.current_cell: list[str] = []
        self.current_row_has_header = False
        self.in_cell = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "title":
            self.in_title = True
            return
        if tag == "a":
            self.current_link_href = attrs_dict.get("href")
            self.current_link_text = []
            return
        if tag == "table":
            self.in_table = True
            self.current_table = {"headers": [], "rows": []}
            return
        if tag == "tr" and self.in_table:
            self.in_row = True
            self.current_row = []
            self.current_row_has_header = False
            return
        if tag in {"th", "td"} and self.in_row:
            self.in_cell = True
            self.current_cell = []
            if tag == "th":
                self.current_row_has_header = True

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_chunks.append(data)
        if self.current_link_href is not None:
            self.current_link_text.append(data)
        if self.in_cell:
            self.current_cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False
            return
        if tag == "a" and self.current_link_href is not None:
            href = self.current_link_href.strip()
            text = " ".join(part.strip() for part in self.current_link_text if part.strip())
            self.links.append(
                {
                    "text": text,
                    "url": urljoin(self.base_url, href) if self.base_url else href,
                }
            )
            self.current_link_href = None
            self.current_link_text = []
            return
        if tag in {"th", "td"} and self.in_cell:
            cell_text = " ".join(part.strip() for part in self.current_cell if part.strip())
            self.current_row.append(cell_text)
            self.current_cell = []
            self.in_cell = False
            return
        if tag == "tr" and self.in_row and self.current_table is not None:
            if self.current_row_has_header and not self.current_table["headers"]:
                self.current_table["headers"] = self.current_row
            elif any(cell for cell in self.current_row):
                self.current_table["rows"].append(self.current_row)
            self.current_row = []
            self.current_row_has_header = False
            self.in_row = False
            return
        if tag == "table" and self.current_table is not None:
            if self.current_table["headers"] or self.current_table["rows"]:
                self.tables.append(self.current_table)
            self.current_table = None
            self.in_table = False


def parse_html_document(html_text: str, base_url: str | None = None) -> dict[str, Any]:
    parser = _DocumentParser(base_url=base_url)
    parser.feed(html_text)
    parser.close()
    title = " ".join(part.strip() for part in parser.title_chunks if part.strip())
    return {
        "title": title,
        "links": parser.links,
        "tables": parser.tables,
    }
