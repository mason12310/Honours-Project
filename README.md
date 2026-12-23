# Replication package

Not as Bad as Scanners Say: An Empirical Study of Security Issues of GitSkills Python Agent Skills

Skills are identified by an opaque package ID assigned by our pipeline. Skill files,
payloads and raw scanner output are not redistributed (third-party code, possible
credentials). No skill code was executed.

| Folder | Paper | Contents |
|---|---|---|
| `scanner/` | RQ2 (method) | our static scanner (109 rules), rule list and labeller |
| `rq1_existing_scanners/` | RQ1 | 140-skill random sample: Cisco, SkillSieve and SkillSpector flags, final manual verdict and reason for every skill, and the second rater's check |
| `rq2_malskillbench/` | RQ2 (results) | per-skill labels of our scanner, Cisco, SkillSpector and SkillSieve on MalSkillBench, SkillSieve's raw layer-1 results, and the script that reproduces ours |
| `rq3_review/` | RQ3 | per batch: scanner labels, both LLM reviewers' verdicts and reasons, disagreements; adjudication sheets and the final verdict for all 6,360 skills labelled MALICIOUS; per-rule precision; Reviewer 2's prompt and Reviewer 1's protocol and context script |
| `skillsieve_comparison/` | supporting | SkillSieve vs our scanner on batch 10, and a sample of skills flagged only by SkillSieve |
| `review_tool/` | RQ1 | desktop app used for the manual review and the second rater's check (source only; no skill data) |
| `figures/` | supporting | pipeline and review diagrams (supplementary; not in the paper) |
| `tools/` | Data, RQ2, RQ3 | scripts that recompute the copy rate, unique counts, review statistics (kappa with CIs, adjudication split) and SkillSieve's MalSkillBench results |

Each folder has its own README.

## Headline numbers

- RQ1 (static mode, 140 random skills): Cisco flags 43, SkillSieve 49, SkillSpector 60;
  none is malicious. Final verdicts over all 140: 123 false positive, 9 risky, 8 dual-use.
  Second rater agreement 120/140 (kappa 0.55).
- RQ2 (MalSkillBench, MALICIOUS label): precision 84.2% (ours), 81.6% (Cisco),
  75.1% (SkillSpector), 58.4% (SkillSieve layer 1); our recall 17.4%.
- RQ3: of 142,885 skills, 6,360 labelled MALICIOUS. 1,201 contain malicious code
  (1,136 research benchmark, 63 test fixture, 2 in the wild), 42 dual-use, 585 risky,
  4,532 false positive. Reviewer agreement: kappa 0.68 (six verdicts), 0.98 (malicious vs other).
