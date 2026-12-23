# Tools

Scripts used to compute numbers in the paper from the public GitSkills dataset
(Hugging Face `mvaccargiu/gitskills`). None of them executes skill code.

| Script | Produces |
|---|---|
| `check_copies.py GITSKILLS_CACHE` | how many of the 214,680 script-bearing skills are distinct (214,529, 99.9%) |
| `unique_counts.py GITSKILLS_CACHE final_verdicts.csv [PACKAGES...]` | SKILL.md rows vs distinct contents in GitSkills, and distinct-content counts for the 6,360 reviewed skills (6,354) and the 1,201 malicious ones (1,201); reads `metadata.json` from the skill packages (folders or zips) |
| `review_stats.py` (run from the package root) | RQ3 label distribution, final verdict counts, reviewer agreement and kappa with 95% bootstrap CIs (six verdicts: 0.68 [0.67, 0.70]; malicious vs other: 0.98 [0.98, 0.99]), the 36 binary disagreements, and the 100-adjudication split (45 / 52 / 3); needs only the Python standard library |
| `run_skillsieve_msb.py MALWARE_DIR BENIGN_DIR --cmd SKILLSIEVE --extra=--json-output` | SkillSieve layer-1 results on MalSkillBench (`rq2_malskillbench/skillsieve_msb_results.json`) |

`GITSKILLS_CACHE` is the dataset folder in the Hugging Face cache (Arrow files).
Requirements: Python 3.10+, `pyarrow`, `pandas`.
