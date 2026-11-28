# issue-next Output Format

`rank-issues.mjs` writes Markdown to stdout. Cursor should paste the report for the user without modifying bucket names.

```markdown
# Issue next — <owner/repo> — <ISO date>

## Pick (lane-ready, no open PR)
1. **#<n>** <priority> · <title> — <one-line why>
2. **#<n>** <priority> · <title> — <one-line why>
3. **#<n>** <priority> · <title> — <one-line why>
4. **#<n>** <priority> · <title> — <one-line why>
5. **#<n>** <priority> · <title> — <one-line why>

## Plan

### Stage 1 (parallel hint — different tracks)
- **#<n>** [track:issue-lane, pairs-with:#<m>] — Track issue-lane
- **#<m>** [track:install, pairs-with:#<n>] — Track install

### Stage 2 (sequence hint — same track)
- **#<p>** [track:issue-lane, conflicts-with:#<n>] — after #<n> on Track issue-lane

## Parallel hints
- **#<n>**: track:issue-lane, pairs-with:#<m>
- **#<m>**: track:install, pairs-with:#<n>
- **#<p>**: track:issue-lane, conflicts-with:#<n>

## In flight (open PR on issue)
- **#<n>** · <title> — PR #<pr> open (<pr title>)

## Merged on dev (stale issue state)
- **#<n>** · <title> — merged dev PR #<pr> references this issue (<pr title>)

## Local WIP
- **#<n>** · phase: <phase> — lane state at `.context/issue-<n>-lane-state.json`

## Not lane-ready
- **#<n>** · <title> — missing label `<label>`
- **#<n>** · <title> — blocked label `<label>`

## Counts
| Bucket | Count |
|--------|------:|
| Lane-ready (eligible for Pick) | <n> |
| In flight (PR) | <n> |
| Merged on dev (stale issue state) | <n> |
| Local WIP | <n> |
| Not lane-ready | <n> |
| Blocked | <n> |
| **Open issues inspected** | <n> |

## Limited view
Only the first <limit> <truncated result sets> were inspected. Increase `--limit` for broader ranking.

---
**Next step (manual):** choose an issue, ensure branch `*/issue-<N>-*`, then `/issue-lane <N>`.
```

## Empty Buckets

For empty report buckets, the script prints `None.` except Pick, which prints either `No open issues found.` or `No lane-ready issues without open PR or active local lane.`

## Limits And Recommendation Cap

Pick contains at most five issues. In flight, Merged on dev, Local WIP, and Not lane-ready list all matching open issues or local state files found in the current repository.

By default, the ranker inspects 100 open issues, 100 open PRs, and 100 merged PRs targeting `dev`. If any GitHub result set exceeds the inspected limit, the report includes the Limited view section. Counts describe inspected open issues, not an authoritative repository total.

GitHub issue bodies and open PR bodies are not fetched or printed. Merged `dev` PR bodies are fetched only to parse local closing keywords as a stale issue-state signal; body text is not printed. Titles, labels, and lane-state strings are escaped before Markdown output.

## Plan And Parallel Hints

Plan uses only issues shown in Pick. Stages are ordered; complete or intentionally skip earlier stages before starting later stages.

Plan stage labels based on tracks are advisory. An issue's track comes from its explicit `track:<kebab-name>` label (the first valid `track:*` label wins); there is no title/path inference. The known set of track names is declared in `.issue-lane/repo.json` under `tracks`. When that declaration is present, an issue carrying an undeclared valid `track:*` label produces a stderr warning (`issue-next: warning: issue #<n> uses undeclared track "<name>" ...`) but ranking continues. An issue with no valid `track:*` label is `track:unclassified` and is ranked by priority only, with no parallel, sequence, or wait hints. Operators must still manually validate any hint before using it for scheduling.

Within a stage marked `parallel hint — different tracks`, issues are candidates to consider for concurrent work in separate worktrees with separate operators after manual validation. Within a stage marked `sequence hint — same track`, run the listed issues in order unless manual review proves they are independent. Within a stage marked `wait hint — same track in flight`, inspect the open PR on that track before starting the listed pick.

Parallel hints are machine-readable advisory tags for each Pick issue:

| Hint | Meaning |
| --- | --- |
| `track:<name>` | Taken from the issue's explicit `track:<kebab-name>` label (first valid one wins). Group with other Pick issues sharing the same track name. |
| `track:unclassified` | The issue carries no valid `track:*` label; treat as manual/no-track. Ranked by priority only, with no parallel-safety, same-track blocking, or wait hints. |
| `conflicts-with:#<n>` | Same-track Pick issue; run sequentially under the default policy. |
| `blocked-by:in-flight` | An open PR is already linked to an issue on the same track; manually inspect it before starting related work. |
| `pairs-with:#<n>` | Different-track Pick issue in the same `parallel hint — different tracks` stage; candidate to consider for separate concurrent operators after manual validation. |
