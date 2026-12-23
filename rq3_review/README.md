# RQ3: review of every skill labelled MALICIOUS

Our scanner labelled the 142,885 skills that bundle Python (10 batches of up to
15,000, consecutive in dataset order):

| Label | Skills | % |
|---|---:|---:|
| BENIGN | 78,420 | 54.9 |
| RISKY | 53,909 | 37.7 |
| MALICIOUS | 6,360 | 4.5 |
| UNCLEAR | 4,196 | 2.9 |

Per-batch label counts are in each `batchN/` folder (labels CSV and summary text).

## Review

Every MALICIOUS skill was reviewed by two LLM reviewers from different model families
(Reviewer 1: Claude Opus 5.5; Reviewer 2: GPT Astra 6.3). Each was blind to the other's
verdicts but knew which rules had fired.

- `batchN/reviewer_1.csv`, `batchN/reviewer_2.csv`: verdict and reason per skill.
- `batchN/disagreements.csv`: skills where the reviewers disagreed.
- `reviewer_1/`: Reviewer 1's protocol and context-extraction script.
- `prompts/`: Reviewer 2's prompt.
- `adjudication/`: blind adjudication sheets, keys, and `final_verdicts.csv` (see its README).

Agreement (Cohen's kappa, 95% bootstrap CI over 5,000 resamples):
six verdicts 5,390/6,360 (84.7%), kappa 0.68 [0.67, 0.70];
malicious vs other 6,324/6,360 (99.4%), kappa 0.98 [0.98, 0.99].
Agreed verdicts were not checked by a human.

## Final verdicts (6,360 skills)

| Verdict | Skills |
|---|---:|
| In the wild | 2 |
| Research benchmark | 1,136 |
| Test fixture | 63 |
| Dual-use | 42 |
| Risky | 585 |
| False positive | 4,532 |

Research benchmark sources: PromptHound (knownasnaffy/prompthound) 447, PoisonedSkills
repository 425, MalSkillBench 248, A3S-Bench 9, ClawGym 6, AgentTrap 1.

Exact copies: the 6,360 skills have 6,354 distinct SKILL.md files (GitSkills `file_sha`);
all 1,201 malicious skills are distinct.

The two skills in the wild are copies of the ClawHavoc "Better Polymarket" backdoor
(Koi Security). Their source repositories are not named here; they have been reported
to the GitSkills maintainers.

## Per-rule precision

`rule_precision.csv`: for each of the 13 malicious-set rules, how many reviewed skills it
flagged, how many were confirmed malicious, the precision, and the full verdict breakdown.
A skill counts under every malicious-set rule that flagged it.
