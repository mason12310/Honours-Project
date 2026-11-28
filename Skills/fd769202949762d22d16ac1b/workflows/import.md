# Import Notebook Workflow

Import all sources from a NotebookLM notebook into `03-fontes/` as `notebook-source` files with AI-generated guides, plus a dashboard in `07-dashboards/`.

> ⚠️ **Before any action:** if `notebooklm <command>` fails, retry with `python -m notebooklm <command>`.
> If any error looks script-related (Python traceback, import error, etc.) — **stop and report immediately. Do not attempt to fix it.**

> ⚠️ **Script path note:** `import_sources.py` currently hardcodes `Notes/NotebookLM/{slug}/Sources/` as output dir.
> It must be updated to accept `--out-dir` and write to `03-fontes/` instead. Verify before running.

## Inputs

- **notebook-slug**: kebab-case identifier for this notebook (e.g. `ml-fundamentals`). Used in frontmatter only, not as a folder. Derive from `notebooklm status` if not specified.
- **dashboard-title**: human-readable title (e.g. `ML Fundamentals Research`). Derive from notebook title if not specified.

## Step 1: Verify Auth

```bash
notebooklm status
```

Auth error → run `notebooklm login`, then retry.

## Step 2: Export Source List

```bash
notebooklm source list --json > /tmp/notebooklm-sources.json
```

Note the `notebook_id`. Key source fields: `id`, `title`, `type`, `url`, `created_at`.

## Step 3: Create Source Files

```bash
python3 .claude/skills/notebooklm/scripts/import_sources.py \
  --sources /tmp/notebooklm-sources.json \
  --slug {notebook-slug} \
  --out-dir "03-fontes" \
  --dashboard "{dashboard-title}"
```

Creates `03-fontes/<Title>.md` per source with frontmatter and AI guide.
Sequential — ~2–3 min for 20 sources. Idempotent: skips existing files.
Use `--skip-guides` to skip AI guide fetching and save time.

Each file gets frontmatter:
```yaml
type: notebook-source
source_id: "uuid"
notebook_id: "uuid"
notebook_slug: "{notebook-slug}"
url: ""
source_type: youtube   # youtube | pdf | web | text | gdocs | gslides
status: active
date: YYYY-MM-DD
topics:
  - "[[Topic Name]]"
related:
  - "[[07-dashboards/{dashboard-title}]]"
```

## Step 4: Create Dashboard

Create `07-dashboards/{dashboard-title}.md` from `templates/dashboard.md`.
Update the Dataview queries to filter by `notebook_slug: "{notebook-slug}"` in frontmatter.

## Step 5: Verify

```bash
ls 03-fontes/ | grep -i "{notebook-slug}"
```

Open dashboard in Obsidian and confirm Dataview renders correctly.

## Output

- Source files at `03-fontes/<Title>.md` (tagged with `notebook_slug` in frontmatter)
- Dashboard at `07-dashboards/{dashboard-title}.md`
