#!/usr/bin/env python3
"""Resolve [N] citations in NotebookLM answers to [[wikilinks]].
 
Usage:
  # Preview resolved text to stdout
  python3 resolve_citations.py \
    --qa /tmp/qa.json \
    --sources /tmp/sources.json \
    --slug my-notebook
 
  # Write as vault synthesis note
  python3 resolve_citations.py \
    --qa /tmp/qa.json \
    --sources /tmp/sources.json \
    --slug my-notebook \
    --passages /tmp/passage-map.json \
    --title "Core Concepts — Backpropagation" \
    --dashboard "ML Fundamentals Research" \
    --output "04-sinteses/2026-04-04 Core Concepts — Backpropagation.md"
 
Citation resolution strategy:
  NotebookLM's references[] repeats chunks with different citation_numbers.
  The answer's [N] markers correspond to the Nth UNIQUE chunk (deduplicated
  by cited_text[:100]), NOT to citation_number directly.
 
  Steps:
  1. Deduplicate references by cited_text -> ordered unique chunks
  2. Map [N] -> Nth unique chunk -> source_id -> source file title
  3. Expand citation specs: [1, 2] and [3-5] -> individual numbers
  4. Dedup consecutive same-source refs in output
  5. Links: [[03-fontes/Title#Passage N|Title]] when --passages provided
"""
import argparse
import json
import re
import sys
from pathlib import Path
 
VAULT = Path.cwd()  # Run from vault root
 
 
def build_source_map(sources_file: str) -> dict[str, str]:
    """Build source_id -> safe filename (no extension) mapping."""
    with open(sources_file) as f:
        data = json.load(f)
 
    mapping = {}
    for s in data["sources"]:
        title = s["title"].strip()
        if title == "- YouTube" or len(title) < 3:
            continue
        safe = re.sub(r'[/:*?"<>|]', '-', title)
        safe = re.sub(r'\s+', ' ', safe).strip()
        if len(safe) > 120:
            safe = safe[:120].rstrip(' -')
        mapping[s["id"]] = safe
    return mapping
 
 
def expand_citation_spec(spec_text: str) -> list[int]:
    """Expand '1, 2, 5-8' into [1, 2, 5, 6, 7, 8]."""
    numbers = []
    for part in spec_text.split(','):
        part = part.strip()
        if '-' in part:
            try:
                a, b = part.split('-', 1)
                numbers.extend(range(int(a.strip()), int(b.strip()) + 1))
            except ValueError:
                continue
        else:
            try:
                numbers.append(int(part))
            except ValueError:
                continue
    return numbers
 
 
def build_chunk_map(references: list[dict]) -> dict[int, dict]:
    """Map answer [N] -> Nth unique chunk (1-based, order of first appearance)."""
    seen_texts = {}
    chunks = {}
    for ref in references:
        key = ref.get("cited_text", "")[:100]
        if key and key not in seen_texts:
            idx = len(seen_texts) + 1
            seen_texts[key] = idx
            chunks[idx] = ref
    return chunks
 
 
def resolve_answer(
    answer: str,
    references: list[dict],
    source_map: dict[str, str],
    sources_dir: str,
    passage_map: dict[str, dict[str, int]] | None = None,
) -> tuple[str, list[str], dict]:
    """Replace [N] markers with [[wikilinks]].
 
    Returns (resolved_text, cited_source_titles, stats).
    """
    chunk_map = build_chunk_map(references)
    cited_sources: set[str] = set()
    total_sources: set[str] = set(source_map.values())
    passage_hits = 0
    passage_misses = 0
 
    def make_wikilink(title: str, ref: dict | None = None) -> str:
        nonlocal passage_hits, passage_misses
        anchor = ""
        if passage_map and ref:
            sid = ref["source_id"]
            chunk_key = ref.get("cited_text", "")[:100]
            passage_num = passage_map.get(sid, {}).get(chunk_key)
            if passage_num:
                anchor = f"#Passage {passage_num}"
                passage_hits += 1
            else:
                passage_misses += 1
        return f"[[{sources_dir}/{title}{anchor}|{title}]]"
 
    def replace_citation(match):
        numbers = expand_citation_spec(match.group(1))
        seen: set = set()
        links = []
        for n in numbers:
            ref = chunk_map.get(n)
            if not ref:
                continue
            sid = ref["source_id"]
            title = source_map.get(sid)
            if not title:
                continue
            chunk_key = ref.get("cited_text", "")[:100]
            passage_num = None
            if passage_map:
                passage_num = passage_map.get(sid, {}).get(chunk_key)
            dedup_key = (sid, passage_num) if passage_num else (sid,)
            if dedup_key in seen:
                continue
            seen.add(dedup_key)
            cited_sources.add(title)
            links.append(make_wikilink(title, ref))
        return f" ({', '.join(links)})" if links else match.group(0)
 
    resolved = re.sub(r'\[(\d+(?:\s*[-,]\s*\d+)*)\]', replace_citation, answer)
 
    stats = {
        "unique_chunks": len(chunk_map),
        "total_refs": len(references),
        "cited_sources": len(cited_sources),
        "total_sources": len(total_sources),
        "uncited_sources": sorted(total_sources - cited_sources),
        "passage_hits": passage_hits,
        "passage_misses": passage_misses,
    }
    return resolved, sorted(cited_sources), stats
 
 
def main():
    parser = argparse.ArgumentParser(description="Resolve NotebookLM citations to wikilinks")
    parser.add_argument("--qa", required=True, help="Path to notebooklm ask --json output")
    parser.add_argument("--sources", required=True, help="Path to notebooklm source list --json output")
    parser.add_argument("--slug", required=True, help="Notebook slug (used in output note frontmatter)")
    parser.add_argument("--sources-dir", default="03-fontes", help="Vault-relative directory of source files (default: 03-fontes)")
    parser.add_argument("--title", help="Synthesis note title (required for --output)")
    parser.add_argument("--dashboard", help="Dashboard title for related links (required for --output)")
    parser.add_argument("--output", help="Vault-relative output path, e.g. 04-sinteses/2026-04-04 Title.md")
    parser.add_argument("--passages", help="Passage mapping JSON from extract_passages.py (enables #Passage N anchors)")
    parser.add_argument("--date", help="Date for frontmatter (default: today)")
    args = parser.parse_args()
 
    source_map = build_source_map(args.sources)
    print(f"Source map: {len(source_map)} entries", file=sys.stderr)
 
    passage_map = None
    if args.passages:
        with open(args.passages) as f:
            passage_map = json.load(f)
        print(f"Passage map: {len(passage_map)} sources", file=sys.stderr)
 
    with open(args.qa) as f:
        qa_data = json.load(f)
 
    resolved, cited_sources, stats = resolve_answer(
        qa_data["answer"], qa_data["references"], source_map, args.sources_dir, passage_map
    )
 
    # Diagnostics
    print(f"Refs: {stats['total_refs']} raw -> {stats['unique_chunks']} unique chunks", file=sys.stderr)
    print(f"Sources cited: {stats['cited_sources']}/{stats['total_sources']}", file=sys.stderr)
    if passage_map:
        print(f"Passage anchors: {stats['passage_hits']} linked, {stats['passage_misses']} source-only", file=sys.stderr)
    if stats["uncited_sources"]:
        print(f"WARNING: {len(stats['uncited_sources'])} sources have no citations in the answer:", file=sys.stderr)
        for s in stats["uncited_sources"]:
            print(f"  - {s}", file=sys.stderr)
 
    if not args.output:
        print(resolved)
        return
 
    if not args.title or not args.dashboard:
        print("ERROR: --title and --dashboard are required when using --output", file=sys.stderr)
        sys.exit(1)
 
    from datetime import date as date_cls
    note_date = args.date or date_cls.today().isoformat()
    dashboard_path = f"07-dashboards/{args.dashboard}"
    sources_dir = args.sources_dir
 
    # DataviewJS: count citations per source file in this note
    sources_re = sources_dir.replace("/", "\\/")
    dvjs = "\n".join([
        "```dataviewjs",
        "const content = await dv.io.load(dv.current().file.path);",
        f'const re = /\\[\\[{sources_re}\\/([^\\]#|]+)/g;',
        "const counts = {};",
        "let m;",
        "while ((m = re.exec(content)) !== null) {",
        "  const name = m[1];",
        "  counts[name] = (counts[name] || 0) + 1;",
        "}",
        "const sorted = Object.entries(counts).sort((a, b) => b[1] - a[1]);",
        'dv.table(["Source", "Citations"], sorted.map(([name, count]) =>',
        f'  [dv.fileLink("{sources_dir}/" + name), count]',
        "));",
        "```",
    ])
 
    uncited_section = ""
    if stats["uncited_sources"]:
        uncited_links = "\n".join(
            f"- [[{sources_dir}/{s}|{s}]]"
            for s in stats["uncited_sources"]
        )
        uncited_section = f"""
## Uncited Sources
 
NotebookLM did not provide granular citations for these sources:
 
{uncited_links}
"""
 
    content = f"""---
type: sintese
status: current
date: {note_date}
source: "notebooklm:{args.slug}"
related:
  - "[[{dashboard_path}]]"
---
 
# {args.title}
 
{resolved}
 
---
 
## Sources Referenced
 
{dvjs}
{uncited_section}"""
 
    output_path = VAULT / args.output
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content)
    print(f"CREATED: {args.output} ({len(resolved)} chars, {stats['cited_sources']}/{stats['total_sources']} sources cited)")
 
 
if __name__ == "__main__":
    main()
 