# Ask Notebook Workflow

Ask a NotebookLM notebook a question and save the answer as a synthesis note in `04-sinteses/` with `[N]` citations resolved to `[[wikilinks]]` pointing to `03-fontes/` source files.

> ⚠️ **Before any action:** if `notebooklm <command>` fails, retry with `python -m notebooklm <command>`.
> If any error looks script-related (Python traceback, import error, etc.) — **stop and report immediately. Do not attempt to fix it.**

> ⚠️ **Script path note:** `extract_passages.py` and `resolve_citations.py` currently hardcode
> `Notes/NotebookLM/{slug}/Sources/` for source file lookups and wikilink generation.
> Both must be updated to use `03-fontes/` and accept `--sources-dir` before running.

## Inputs

- **question**: what to ask (see Question Templates below)
- **title**: short title for the synthesis note (e.g. `Core Concepts — Backpropagation`)
- **notebook-slug**: used to filter sources by `notebook_slug` frontmatter field
- **dashboard-title**: dashboard to link via `related`

## Step 1: Verify Auth

```bash
notebooklm status
```

Auth error → run `notebooklm login`, then retry.

## Step 2: Classify Source (budget check)

| Tier | Criteria | Queries | Max new vault notes |
|---|---|---|---|
| **S** | Article, video < 20min, blog | 1 | 8 |
| **M** | Video 20–60min, paper ≤ 15 pages | 2 | 12 |
| **L** | Video > 60min, paper > 15 pages, book | STOP | — |

**Tier L:** warn before proceeding:
```
⚠️ Large source (>60min or >15 pages). Estimated: ~150k tokens (~$0.60).
(A) Process first 30min / first sections only
(B) Continue anyway
```
Wait for answer. Never auto-proceed.

## Step 3: Ask the Question

```bash
notebooklm ask --new --json "{question}" > /tmp/qa-output.json
```

- `--new`: fresh conversation, no context leak from prior Q&A
- `--json`: structured output with `references[]` for citation resolution

### Question Templates (token-efficient, study-optimized)

**Tier S — single query:**
```
List the 8 core concepts. For each: 1-sentence definition, LaTeX formula if applicable,
1 concrete example, and 1 common misconception.
Then generate 8 flashcards as FRONT | BACK, prioritizing counterintuitive or commonly confused ideas.
```

**Tier M — query 1 (concepts), save to `/tmp/qa-1.json`:**
```
List the 12 fundamental concepts. For each: dense 2-sentence definition,
LaTeX formula if applicable, concrete example, and one idea it is commonly confused with.
```

**Tier M — query 2 (flashcards), run separately with `--new`, save to `/tmp/qa-2.json`:**
```
Generate 12 flashcards as FRONT | BACK.
Prioritize counterintuitive ideas, common confusions, and subtle distinctions.
No redundancy with obvious definitions.
```

> Avoid open-ended prompts ("explain everything about X") — they generate verbose answers
> that cost significantly more tokens to process downstream.

## Step 4: Extract Passages

```bash
python3 .claude/skills/notebooklm/scripts/extract_passages.py \
  --qa /tmp/qa-output.json \
  --sources /tmp/notebooklm-sources.json \
  --sources-dir "03-fontes" \
  --slug {notebook-slug} > /tmp/passage-map.json
```

Appends `## Cited Passages / ### Passage N` sections into `03-fontes/<Title>.md` files. Idempotent.
For multiple Q&As: `--qa /tmp/qa-1.json /tmp/qa-2.json ...`

## Step 5: Resolve Citations

```bash
python3 .claude/skills/notebooklm/scripts/resolve_citations.py \
  --qa /tmp/qa-output.json \
  --sources /tmp/notebooklm-sources.json \
  --sources-dir "03-fontes" \
  --slug {notebook-slug} \
  --passages /tmp/passage-map.json \
  --title "{title}" \
  --dashboard "{dashboard-title}" \
  --output "04-sinteses/{date} {title}.md"
```

Replaces `[N]` markers with `[[03-fontes/Source Title#Passage N|Source Title]]` wikilinks.
Output note includes: resolved answer + DataviewJS citations table + uncited sources section.

**Known limitation:** NotebookLM's `references[]` often covers only a subset of sources even when the answer synthesizes all of them. Uncited sources are listed separately in the note.

## Step 6: Add Flashcards

Append flashcards extracted from the Q&A to `05-revisao/<relevant-file>.md`.
Format: `**FRONT** | BACK`

## Step 7: Verify

Open the synthesis note in Obsidian and confirm:
- [ ] `[N]` markers replaced by wikilinks pointing to `03-fontes/`
- [ ] Clicking a wikilink opens the correct source file at `#Passage N`
- [ ] DataviewJS citations table renders
- [ ] Uncited Sources section is present

## Batch Mode

For multiple questions: each gets `--new`. Run `extract_passages.py` once with all accumulated Q&A files before resolving.

```bash
# Accumulate all QA files
python3 .../extract_passages.py --qa /tmp/qa-1.json /tmp/qa-2.json --sources-dir "03-fontes" ...

# Then resolve each separately
python3 .../resolve_citations.py --qa /tmp/qa-1.json --output "04-sinteses/{date} Concepts.md" ...
python3 .../resolve_citations.py --qa /tmp/qa-2.json --output "04-sinteses/{date} Flashcards.md" ...
```

## Output

- Synthesis note at `04-sinteses/{date} {title}.md`
- Source files at `03-fontes/<Title>.md` enriched with `## Cited Passages`
- Flashcards appended to `05-revisao/`
- All citations resolved to `[[03-fontes/Source Title#Passage N]]`
