# RQ1: manual analysis of existing skill scanners on 140 GitSkills skills

This folder lets a reviewer check the manual analysis behind RQ1: which skills were assessed,
what each scanner reported for each skill, and the verdict and reason we assigned.

## Sample

- 140 skills drawn at random from the 7,885 skills of batch 10 (Python's `random.sample`
  over the sorted package IDs, `random.seed(1)`).
- IDs: `sample_ids.txt`. Skills are identified by an opaque package ID assigned by our pipeline; the skill files
  themselves are not included (third-party code).
- 140 skills estimate a proportion within ±8.3% at 95% confidence.

## Scanners and how they were run

All scanners were run offline; no LLM stage was used.

| Scanner | Version | Configuration | Counted as flagged when |
|---|---|---|---|
| Cisco Skill Scanner | — | static analysers only (YARA patterns, bytecode, pipeline taint, correlation) | `is_safe` is false (any HIGH or CRITICAL finding) |
| NVIDIA SkillSpector | 2.14.0 | `--no-llm`, one skill per run | recommendation is `DO_NOT_INSTALL` (risk score above 50) |
| SkillSieve | as in the SkillSieve comparison folder | first (static, heuristic) layer only | layer-1 verdict is `suspicious` |

Commands (Windows):

```
skill-scanner scan-all <sample folder> --recursive --lenient --format json --output-json cisco_sample140.json
for /d %d in (<sample folder>\*) do skillspector scan "%d" --no-llm --format json > "out\%~nd.json"
```

Sampling: `ids = sorted(batch-10 package IDs); random.seed(1); random.sample(ids, 140)`.

## Manual review

- All 140 skills were reviewed by the first author, including the 54 that none of the three
  existing scanners flagged (to measure what the scanners miss), in a review tool that showed
  each scanner finding alongside the skill's files. No skill code was executed.
- Verdicts follow the definitions in the paper (Table "Review verdicts"): false positive,
  risky, dual-use, or a malicious verdict (in the wild, research benchmark, test fixture).
- Skills also reviewed in the main study (RQ3) were rechecked here; where the recheck changed the
  verdict, `verdict_source` is `RQ1 manual review (recheck)`.

## `rq1_verdicts.csv` columns

| Column | Meaning |
|---|---|
| `package_id` | opaque package ID from our pipeline |
| `our_scanner_label` | label from our scanner (BENIGN / RISKY / MALICIOUS / UNCLEAR) |
| `cisco_unsafe`, `cisco_high_critical_rules` | Cisco flag and the HIGH/CRITICAL rules behind it |
| `skillsieve_l1_suspicious`, `skillsieve_evidence_categories` | SkillSieve layer-1 flag and its evidence categories |
| `skillspector_recommendation`, `skillspector_score`, `skillspector_high_critical_issues` | SkillSpector verdict, risk score and HIGH/CRITICAL issue types |
| `verdict` | our manual verdict (false positive / risky / dual-use / malicious) |
| `verdict_source` | `RQ1 manual review`, `main study (RQ3)`, or `RQ1 manual review (recheck)` |
| `reason` | short reason for the verdict |

## Second rater

A second author checked every verdict (`second_rater_check.csv`: agree yes/no, alternative
verdict and comment for each of the 140 skills). The check was not independent: the second
rater saw the first author's verdicts.

- Agreement: 120 of 140 skills (85.7%), Cohen's kappa = 0.55. Neither author judged any skill malicious.
- All 20 disagreements were false positive (first author) vs risky (second author).
- Resolved by discussion: 2 skills changed to risky (82d7fb481ec6dc2e482eab28, sub-agents run with
  `--yolo`; cf13e370e56387e96ec49a9f, unquoted values in a `shell=True` command); 18 stayed false
  positive (own API key read from an environment variable, calls to fixed official endpoints,
  argument-list subprocess calls, official vendor installers). These two rows have
  `verdict_source` = `RQ1 manual review (second-rater discussion)`.

## Status

Final verdicts for all 140 skills: 123 false positive, 9 risky, 8 dual-use, 0 malicious.

| Scanner | Flagged | False positive | Risky | Dual-use | Malicious |
|---|---|---|---|---|---|
| Cisco Skill Scanner | 43 | 27 | 9 | 7 | 0 |
| SkillSieve (layer 1) | 49 | 41 | 4 | 4 | 0 |
| NVIDIA SkillSpector | 60 | 45 | 8 | 7 | 0 |

Of the 54 skills flagged by none of them, 53 are false positive and 1 is dual-use.

## Not included, and why

- Skill files and raw scanner JSON output: they contain third-party code, URLs and possibly
  credentials. The per-skill flags and rules are summarised in `rq1_verdicts.csv` instead.
