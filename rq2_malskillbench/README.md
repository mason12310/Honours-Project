# Validation on MalSkillBench

Our scanner and labeller run on the public MalSkillBench release
(github.com/lxyeternal/MalSkillBench, commit 1a82bb2, Dataset/Skills):
3,434 malicious and 3,914 benign skills. Files were read only; nothing executed.

`run_msb.py <tools_dir> <skills_root> <out_csv>` reproduces `malskillbench_labels.csv`.

| Positive label        | Recall            | Benign flagged    | Precision |
|-----------------------|-------------------|-------------------|-----------|
| MALICIOUS             | 17.4% (596/3,434) | 2.9% (112/3,914)  | 84.2%     |
| MALICIOUS or RISKY    | 55.4% (1,904/3,434) | 33.4% (1,306/3,914) | 59.3% |

Note: the public release differs slightly in size from the paper's 3,944/4,000.

## Comparison with Cisco Skill Scanner, NVIDIA SkillSpector and SkillSieve

`malskillbench_scanner_comparison.csv` lists, for every skill, our label, Cisco's
flag (`is_safe` false; static analysers only) and SkillSpector's recommendation
(`--no-llm`; flagged when `DO_NOT_INSTALL`) and SkillSieve's layer-1 result
(`skillsieve scan <skill> --max-layer 1 --json-output`; flagged when the layer-1
verdict is `suspicious`, i.e. score >= 0.3). An empty value means the scanner
produced no output for that skill; `load_failed` marks four benign skills Cisco
could not load (invalid UTF-8), which are not counted as flagged.

| Scanner (flagged when)        | Precision | Recall              | Benign flagged    |
|-------------------------------|-----------|---------------------|-------------------|
| Ours (MALICIOUS)              | 84.2%     | 17.4% (596/3,434)   | 2.9% (112/3,914)  |
| Cisco (`is_safe` false)       | 81.6%     | 46.8% (1,575/3,362) | 9.0% (354/3,913)  |
| SkillSpector (DO_NOT_INSTALL) | 75.1%     | 34.9% (1,196/3,425) | 10.1% (396/3,914) |
| SkillSieve layer 1 (suspicious) | 58.4%   | 29.1% (977/3,361)   | 17.8% (695/3,908) |

Cisco produced no output for 72 malicious skills and one benign skill, SkillSpector
for 9 malicious skills, and SkillSieve for 73 malicious and 6 benign skills (74 have no
SKILL.md where SkillSieve looks for it); these are excluded from that scanner's counts.
Counting them as misses gives recall 45.9% (Cisco), 34.8% (SkillSpector) and 28.5% (SkillSieve).

`skillsieve_msb_results.json` holds SkillSieve's per-skill layer-1 verdict and score with a
summary; SkillSieve's evidence text is omitted because it quotes skill content.
