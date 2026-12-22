# Verdict Browser

Avalonia desktop browser for the SkillsCheck RQ1 review dataset. Runs on Windows and macOS with the .NET 10 SDK.

## Run

On Windows, double-click `Start-Windows.cmd`, or run from the repository root:

```powershell
dotnet run --project VerdictBrowser -- DataSlice01
```

On macOS, run from the repository root:

```bash
bash VerdictBrowser/Start-Mac.command
```

Without a dataset argument, the app searches upward from its working directory and executable directory for `DataSlice01`. The **Open dataset…** button also accepts the `DataSlice01/rq1_scanner_comparison` directory. Paths are resolved with cross-platform .NET APIs; the data is not embedded in the executable.

Expected dataset layout:

```text
DataSlice01/
  packages/<package_id>/SKILL.md
  packages/<package_id>/metadata.json
  rq1_scanner_comparison/reviewer_check.csv
  rq1_scanner_comparison/rq1_verdicts.csv
  full_scanner_results/per_skill_summary.csv
  full_scanner_results/all_findings.csv
```

## Review workflow

- The narrow **#** column identifies each package by a stable number in the loaded dataset. **Your verdict** shows the saved verdict, **Agree** when you agreed without a separate verdict, or **—** when no verdict is saved. Returning from a review keeps the table's position and sorting while updating the saved answer. Disagreements (`no`) have a pale red background. The last opened package has a blue marker beside its number and a light blue background unless it is a disagreement; its red background then stays visible. Before any package is opened, or while filters hide it, the first visible result gets the blue marker. This marker does not open a review or move the scroll position. Vertical scrollbars use a full-width, non-hiding style throughout the app whenever scrolling is needed.
- All 140 packages from `per_skill_summary.csv` are shown by default and can receive an answer, including packages that were not flagged. Existing review-sheet rows are retained. The dashboard shows packages, reported findings, pending answers and saved answers. Search includes the detailed finding descriptions, source paths, rules and snippets. Filters select review status, reference verdict and scanner flags; column headers sort the table. A source verdict of `not flagged` is displayed as **No manual verdict** in the reference column, filter and review card. The original CSV value is preserved. The separate scanner status "Not flagged" means that no flag threshold was reached, rather than an independently verified safety verdict.
- Click a row to open its review. The left pane shows `our_verdict` and `our_reason` from `reviewer_check.csv` when a row exists. Otherwise the reference verdict comes from `per_skill_summary.csv`, with a reason from the earlier RQ1 export where available. The source is identified in the card.
- **Findings** shows detailed rows from `all_findings.csv`, ordered by severity, with scanner/severity filters and text search. The selected finding's rule, category, description, exported snippet and source-file preview are visible together. The reported source line is highlighted and scrolled into view. With a missing line, the file opens at the beginning without inventing a location. **Browse file** opens the same location in the full file tree.
- Exact duplicate exported rows are grouped, with a repeat count and all original CSV record numbers shown. Summary counters retain the original reported counts. SkillSieve's missing severity is labelled **Unspecified** and remains visible by default. Missing snippets/descriptions and flagged scanners without evidence rows are labelled explicitly. Count mismatches between the two full-result CSVs appear as warnings.
- Exported snippets have masking and a 400-character limit. The local source preview contains the original file text. SkillSieve's reported lines can be offset; compare the matched snippet with the surrounding source. The app does not treat a scanner finding as a confirmed error.
- **Scanner summary** shows flag decisions, scores and finding totals from `per_skill_summary.csv`, with the earlier rule summaries from `rq1_verdicts.csv` labelled separately.
- **Open SKILL.md** switches to the package file browser. Expand folders to inspect scripts and references. Text is displayed with line numbers; find searches the current file. This viewer never executes package code or interprets Markdown/HTML. Preview is limited to 2 MB per file; binary files and symbolic links are not previewed.
- Select `yes` or `no`, enter your verdict when disagreeing, and add an optional comment. **Save** or **Ctrl+S** / **Cmd+S** saves to `reviewer_check.csv`. With `yes`, `your_verdict (if no)` is cleared. With `no`, a nonempty verdict is required; the verdict is free text.
- **Save and next** saves and opens the next row in the current filtered/sorted table. After the last row it returns to the table. The queue remains stable while reviewing; the filters are reapplied on return.
- A package absent from `reviewer_check.csv` is editable. Its first save appends a row containing the package ID, scanner flag sources, reference verdict/reason and your answer. Later saves update that row without duplication. Opening or closing a card alone never adds rows.
- Closing an edited card asks before discarding its unsaved changes. Nothing is autosaved on close.

## CSV preservation

For an existing row, saving changes only the three answer fields:

```text
do_you_agree (yes/no)
your_verdict (if no)
your_comment
```

Other fields retain their original CSV spelling and quoting. UTF-8 BOM, line endings, row order, commas, quotes and multiline values are preserved. Existing text encoding artifacts in the source are displayed as supplied.

Appending a row uses the existing header order and line-ending style. If the original file had no final newline, a separator is inserted while keeping the new file without a final newline. Existing rows and unknown columns are preserved; unknown columns in a new row are left empty.

Older datasets without a `full_scanner_results` folder still load the RQ1 summary, and the app explicitly reports that detailed findings are unavailable. If that folder is present, both full-result CSVs must be readable and valid; the app does not silently display missing data as zero findings.

Each save writes and flushes a temporary file in the CSV directory, checks for external changes, and atomically replaces `reviewer_check.csv`. `reviewer_check.csv.bak` contains the version immediately before the most recent successful save. Keep a separate copy if you need the initial review sheet after multiple saves. Both full-result CSVs, `rq1_verdicts.csv` and all package files remain read-only.

If another app changes the review CSV, saving is refused. Copy your unsaved answer, return to the table and use **Reload**, then enter the answer again. Prefer using one writer at a time. The dataset directory needs write permission to save answers and backups.

## Build and tests

```powershell
dotnet build VerdictBrowser -c Release
dotnet test VerdictBrowser/Tests/VerdictBrowser.Tests.csproj
```

Tests cover the real dataset join, reported counts, duplicate provenance, missing evidence and files, CSV preservation/appends, Unicode/multiline answers, backups, validation, external edits, preview bounds, UI filters, source-line highlighting/context and saving answers for all 140 packages. Writes use temporary copies, not the original dataset. UI renders are saved under the test output's `Screenshots` directory.

To publish a standalone Windows build without requiring .NET on the target PC:

```powershell
dotnet publish VerdictBrowser -c Release -r win-x64 --self-contained true -o VerdictBrowser/bin/publish/win-x64
```

On an Apple Silicon Mac, publish with `-r osx-arm64`; on an Intel Mac, use `-r osx-x64`. A macOS `.app` bundle/signing/notarization is not included. This project uses the native Avalonia desktop backend on each platform. Windows is the validation platform for this change; macOS needs a run on an actual Mac.
