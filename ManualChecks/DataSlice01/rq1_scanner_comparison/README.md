# RQ1: manual analysis of existing skill scanners on 140 GitSkills skills

This folder lets a reviewer check the manual analysis behind RQ1: which skills were assessed,
what each scanner reported for each skill, and the verdict and reason we assigned.

## Sample

- 140 skills drawn at random from the 7,885 skills of batch 10 (Python's `random.sample`
  over the sorted package IDs, `random.seed(1)`).
- IDs: `sample_ids.txt`. Skills are identified by their GitSkills package ID; the skill files
  themselves are not included (third-party code). Retrieve them from the GitSkills dataset by ID.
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

- Every skill flagged by at least one scanner was reviewed by the first author.
- For each flagged skill, a review sheet listed the scanner findings behind the flag with the rule,
  file and line and three lines of code either side, read from the skill without executing it.
  URLs and IP addresses were defanged and credential-like strings masked. Where a scanner reported
  the wrong line, the line containing the flagged text was used.
- Verdicts follow the definitions used in the paper (RQ3): false positive, risky, dual-use, or a
  malicious verdict (in the wild, research benchmark, test fixture).
- Skills already reviewed in the main study (RQ3, skills our scanner labelled MALICIOUS) keep that
  verdict (`verdict_source` = `main study (RQ3)`).

## `rq1_verdicts.csv` columns

| Column | Meaning |
|---|---|
| `package_id` | GitSkills package ID |
| `our_scanner_label` | label from our scanner (BENIGN / RISKY / MALICIOUS / UNCLEAR) |
| `cisco_unsafe`, `cisco_high_critical_rules` | Cisco flag and the HIGH/CRITICAL rules behind it |
| `skillsieve_l1_suspicious`, `skillsieve_evidence_categories` | SkillSieve layer-1 flag and its evidence categories |
| `skillspector_recommendation`, `skillspector_score`, `skillspector_high_critical_issues` | SkillSpector verdict, risk score and HIGH/CRITICAL issue types |
| `verdict` | our manual verdict; `not flagged` if none of the three existing scanners flagged the skill |
| `verdict_source` | `RQ1 manual review` or `main study (RQ3)` |
| `reason` | short reason for the verdict |

## Second raters

Reviewers: fill in `reviewer_check.csv` (one row per reviewed skill; record whether you agree with the verdict, your verdict if not, and an optional comment).

## Status

Review complete. All 86 skills flagged by at least one of the three scanners were reviewed:
77 false positive, 8 risky, 1 dual-use, 0 malicious. 54 skills were flagged by none of them.

| Scanner | Flagged | False positive | Risky | Dual-use | Malicious |
|---|---|---|---|---|---|
| Cisco Skill Scanner | 43 | 34 | 8 | 1 | 0 |
| SkillSieve (layer 1) | 49 | 46 | 3 | 0 | 0 |
| NVIDIA SkillSpector | 60 | 51 | 8 | 1 | 0 |

20 skills were flagged by all three scanners.

## Not included, and why

- Skill files and raw scanner JSON output: they contain third-party code, URLs and possibly
  credentials. The per-skill flags and rules are summarised in `rq1_verdicts.csv` instead.
