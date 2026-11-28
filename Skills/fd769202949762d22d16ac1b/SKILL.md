---
name: notebooklm
description: >
  Imports NotebookLM notebooks and sources into the Obsidian vault as a linked
  knowledge graph. Sources become wikilink-able files, Q&A answers get [N]
  citations resolved to [[wikilinks]] with passage-level deep links.
  Use when user says "notebooklm import", "import notebook", "notebooklm ask",
  "ask notebook", "study this", "process this link", "add this paper to the vault",
  or any variation of importing/processing new content through NotebookLM.
  Do NOT use for recall, flashcard review, or searching existing content.
---

# NotebookLM → Vault Knowledge Graph

Turns NotebookLM notebooks into persistent, linked vault knowledge.
Sources become `[[wikilink]]`-able files, Q&A answers get `[N]` citations
resolved to `[[Source Title#Passage N]]`, dashboards tie everything together via Dataview.

---

## Prerequisites

```bash
pip install "notebooklm-py[browser]"
playwright install chromium
notebooklm login          # opens browser — log in with Google
```

Obsidian plugin: **Dataview** (required).

Re-run `notebooklm login` whenever you see auth errors.

---

## Workflow routing

| User says | Workflow |
|---|---|
| "import notebook", "import sources", "notebooklm import" | `../workflows/import.md` |
| "notebooklm ask", "ask notebook", "Q&A", "study this", "process this link" | `../workflows/ask.md` |

> Workflow files live in `../workflows/` (one level above this skill, separate folder).
> This SKILL.md is the entry point and architecture reference.

---

## Vault architecture

```
Vault/
├── Notes/NotebookLM/{notebook-slug}/
│   ├── Sources/          # 1 .md per source (YouTube, PDF, web…)
│   └── QA/               # Q&A notes with resolved citations
└── Notes/Dashboards/
    └── {Dashboard Title}.md   # Dataview queries
```

### Frontmatter: notebook-source

```yaml
type: notebook-source
source_id: "uuid"
notebook_id: "uuid"
url: ""
source_type: youtube        # youtube | pdf | web | text | gdocs | gslides
status: active
date: YYYY-MM-DD
topics:
  - "[[Topic Name]]"
related:
  - "[[Notes/Dashboards/Dashboard Name]]"
```

### Frontmatter: Q&A reference

```yaml
type: reference
status: current
date: YYYY-MM-DD
source: "notebooklm:{notebook-slug}"
related:
  - "[[Notes/Dashboards/Dashboard Name]]"
```

---

## Python scripts

All scripts use `Path.cwd()` as vault root — run from your vault directory.

| Script | Purpose |
|---|---|
| `scripts/import_sources.py` | Creates 1 `.md` per source with frontmatter and AI guide |
| `scripts/extract_passages.py` | Extracts `cited_text` from Q&A references into source files |
| `scripts/resolve_citations.py` | Replaces `[N]` with `[[wikilinks]]` and `#Passage N` anchors |

### import_sources.py

```bash
python3 scripts/import_sources.py \
  --sources /tmp/sources.json \
  --slug {notebook-slug} \
  --dashboard "{Dashboard Title}"
  # --skip-guides   (skip AI guides to save time)
```

- Reads `sources.json` (from `notebooklm source list --json`)
- Creates `Notes/NotebookLM/{slug}/Sources/<Title>.md` per source
- Calls `notebooklm source guide {id} --json` per source (sequential, ~2–3min for 20 sources)
- Idempotent: skips files that already exist

### extract_passages.py

```bash
python3 scripts/extract_passages.py \
  --qa /tmp/qa-1.json [/tmp/qa-2.json …] \
  --sources /tmp/sources.json \
  --slug {notebook-slug} > /tmp/passage-map.json
```

- Deduplicates `cited_text` per source (key = first 100 chars)
- Appends `## Cited Passages / ### Passage N` sections to source files
- Incremental: only adds new passages, never duplicates
- stdout: passage mapping JSON `{source_id: {chunk_key: passage_num}}`

### resolve_citations.py

```bash
python3 scripts/resolve_citations.py \
  --qa /tmp/qa.json \
  --sources /tmp/sources.json \
  --slug {notebook-slug} \
  --passages /tmp/passage-map.json \
  --title "{Q&A note title}" \
  --dashboard "{Dashboard Title}" \
  --output "Notes/NotebookLM/{slug}/QA/{date} {title}.md"
```

- Without `--output`: preview mode (prints resolved text to stdout)
- Deduplicates references by `cited_text` → maps `[N]` to Nth unique chunk
- Expands citation specs (`[1, 2]`, `[3-5]`) into individual numbers
- Replaces `[N]` with `[[Notes/NotebookLM/{slug}/Sources/Title#Passage N|Title]]`
- Output note includes: resolved answer + DataviewJS sources table + uncited sources section

---

## Source classification (budget)

Classify before processing any source:

| Tier | Criteria | Action |
|---|---|---|
| **S** | Article, video < 20min, blog post | 1 query, ≤ 8 flashcards |
| **M** | Video 20–60min, paper ≤ 15 pages | 2 queries, ≤ 12 flashcards |
| **L** | Video > 60min, paper > 15 pages, book | **STOP — see below** |

**Tier L:** warn before continuing:

```
⚠️ Large source detected (>60min or >15 pages).
   Estimated cost: ~150k tokens (~$0.60).
   (A) Process only the first 30min / first sections
   (B) Continue anyway
   Which do you prefer?
```

Wait for response. Never proceed automatically.

---

## Stop rules (never ignore)

- **`notebooklm` or `qmd` error** → report and stop; no workarounds
- **Source not `ready` within 3min** (6 attempts × 30s) → report and stop
- **Tier L without confirmation** → never proceed
- **Operation likely > $0.05 in extra tokens** → confirm with user first
- **Mind map** → do not generate by default; only if user explicitly requests

---

## Quick reference CLI

```bash
notebooklm status          # current notebook + auth check
notebooklm list            # list notebooks
notebooklm use <id>        # switch notebook
notebooklm source list --json > /tmp/sources.json
notebooklm ask --new --json "{question}" > /tmp/qa.json
```
