# Comparison with SkillSieve (batch 10)

Batch 10 holds 7,885 skills; 7,616 remain after removing those our labeller
marked UNCLEAR. SkillSieve's static layer (layer 1) was run on the same skills.

## Agreement (7,616 skills)

|                              | SkillSieve unsafe | SkillSieve safe |
|------------------------------|------------------:|----------------:|
| Ours MALICIOUS or RISKY      | 1,276             | 2,057           |
| Ours BENIGN                  |   845             | 3,438           |

Cohen's kappa = 0.19 (MALICIOUS only vs unsafe: 0.05).

## Sample of 50 skills SkillSieve flagged but our scanner did not label MALICIOUS

`skillsieve_only_sample50.csv`: one row per skill, with our label, SkillSieve's
confidence, categories and flagged locations, the manual verdict, and what the
flagged code actually is. Verdicts: 49 false positive, 1 risky, 0 malicious.

SkillSieve's categories in the sample: obfuscation 30, time_delay 17,
conditional_trigger 5, credential_theft 3, prompt_injection 1, data_exfil 1
(a skill can have several).

### Examples
- **Row 1, obfuscation**: the flagged lines are Office Open XML schema URLs
  in a PowerPoint helper (`scripts/add_slide.py`). Standard document markup.
- **Row 4, time_delay**: a cache-age check using `time.time()`.
  Ordinary caching logic, not a delayed trigger.
- **Row 6 and 7, time_delay**: date arithmetic with `timedelta`.
- **Row 11, obfuscation**: a check for the UTF-8 byte-order mark.
- **Row 12, obfuscation**: an Okta API path string.

## SKILL.md line offsets
In 1,271 of 1,835 SkillSieve findings in SKILL.md (69%), the reported line
did not match the flagged text, which makes manual verification slower.

No code from any skill was executed. Skill IDs are GitSkills package IDs.
