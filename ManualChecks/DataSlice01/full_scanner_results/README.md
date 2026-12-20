# Full scanner results for the 140-skill sample (RQ1)

Every finding reported by Cisco Skill Scanner, SkillSieve (layer 1) and NVIDIA SkillSpector
(2.14.0, `--no-llm`) on the 140 sampled skills (IDs in `sample_ids.txt` of the RQ1 package).

## Files

- `all_findings.csv`: one row per finding (2,113 rows: Cisco 637, SkillSpector 1,324, SkillSieve 152).
  Includes findings below each scanner's flag threshold (e.g. Cisco INFO/LOW), so filter by `severity`.
- `per_skill_summary.csv`: one row per skill: whether each scanner flagged it, its score,
  how many findings each scanner reported, and our final verdict.

## `all_findings.csv` columns

| Column | Meaning |
|---|---|
| `package_id` | GitSkills package ID (folder name in `sample140.zip`) |
| `scanner` | Cisco, SkillSieve or SkillSpector |
| `severity` | Scanner's severity (CRITICAL/HIGH/MEDIUM/LOW/INFO). SkillSieve layer 1 gives none |
| `rule` | Cisco rule ID, SkillSpector pattern, or SkillSieve evidence category |
| `category` | Scanner's category for the rule |
| `title_or_explanation` | Scanner's description of the finding |
| `file` | File inside the skill folder |
| `line` | Line number as reported by the scanner (blank if none). SkillSieve's line is sometimes a few lines off; search the file for the snippet |
| `snippet` | Code or text the scanner matched (line breaks shown as ⏎, cut at 400 characters) |

## Flag definitions (as in the paper)

- Cisco: flagged when `is_safe` is false (any HIGH or CRITICAL finding).
- SkillSieve: flagged when the layer-1 verdict is `suspicious`.
- SkillSpector: flagged when the recommendation is `DO_NOT_INSTALL` (score above 50).

## Masking

URLs are defanged (`hxxp://host[.]name/…`, paths removed), IP addresses written with `[.]`,
key- or token-like strings replaced with `[MASKED-KEY]` / `[MASKED-LONG-STRING]`, and user
names in file paths replaced with `<user>`. Read the original file in `sample140.zip` for full text.
Do not run any code from the skills.
