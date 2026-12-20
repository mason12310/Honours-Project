#!/usr/bin/env python3
"""Build a broad TeXample list index with attribution-friendly metadata."""

from __future__ import annotations

import argparse
import json
import re
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT_JSONL = ROOT / "references" / "texample_full_index.jsonl"
OUT_MD = ROOT / "references" / "texample_full_catalog.md"
LIST_URL = "https://texample.net/list/"
USER_AGENT = "tikz-constraint-harness/0.1"


SKIP_SLUGS = {
    "",
    "about",
    "authors",
    "resources",
    "science",
    "topics",
    "tags",
    "tikz-book-jp",
}


CATEGORY_RULES = [
    ("automata_state", r"automata|state machine|turing|navigation"),
    ("circuit_logic", r"circuit|logic|mosfet|transistor|quantum"),
    ("flow_block", r"flow|workflow|block|process|consort|diagram|chart"),
    ("graph_network", r"graph|network|bayes|neural|dependency"),
    ("tree_hierarchy", r"tree|hierarch|family|scenario|probability|fault"),
    ("geometry_math", r"angle|triangle|circle|cone|sphere|geometry|pythag|polygon"),
    ("plot_chart", r"plot|axis|scatter|bar|bode|function|curve"),
    ("grid_matrix", r"matrix|calendar|table|periodic|grid"),
    ("map_radial", r"mindmap|circular|radial|map"),
    ("decorative_3d", r"3d|decorative|fractal|yantra|totoro|city"),
]


class LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._href: str | None = None
        self._text: list[str] = []
        self.items: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            title = " ".join("".join(self._text).split())
            url = urllib.parse.urljoin(LIST_URL, self._href)
            if is_example_link(title, url):
                self.items.append((title, url))
            self._href = None
            self._text = []


def fetch(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", errors="replace")


def slug(url: str) -> str:
    return urllib.parse.urlparse(url).path.strip("/").split("/")[-1]


def is_example_link(title: str, url: str) -> bool:
    parsed = urllib.parse.urlparse(url)
    if parsed.netloc != "texample.net":
        return False
    item_slug = slug(url)
    if item_slug in SKIP_SLUGS:
        return False
    if any(part in parsed.path for part in ["/author/", "/tag/", "/category/"]):
        return False
    return bool(title and re.search(r"[A-Za-z0-9]", title))


def classify(title: str, url: str) -> str:
    haystack = f"{title} {slug(url)}".lower()
    for category, pattern in CATEGORY_RULES:
        if re.search(pattern, haystack):
            return category
    return "general_tikz"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=LIST_URL)
    args = parser.parse_args()

    link_parser = LinkParser()
    link_parser.feed(fetch(args.url))
    seen: set[str] = set()
    rows = []
    for title, url in link_parser.items:
        item_slug = slug(url)
        if item_slug in seen:
            continue
        seen.add(item_slug)
        rows.append(
            {
                "title": title,
                "slug": item_slug,
                "url": url,
                "category": classify(title, url),
                "license": "TeXample.net CC BY-SA 4.0; preserve URL attribution",
            }
        )
    rows.sort(key=lambda item: (item["category"], item["title"].lower()))
    OUT_JSONL.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )
    lines = [
        "# TeXample Full Catalog",
        "",
        "Generated from https://texample.net/list/. Keep source URL and CC BY-SA 4.0 attribution.",
        "",
    ]
    current = None
    for row in rows:
        if row["category"] != current:
            current = row["category"]
            lines.extend([f"## {current}", ""])
        lines.append(f"- [{row['title']}]({row['url']})")
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"count": len(rows), "jsonl": str(OUT_JSONL), "md": str(OUT_MD)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
