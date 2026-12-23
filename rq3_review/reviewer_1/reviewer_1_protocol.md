# Reviewer 1 protocol (Claude Opus 5.5)

Reviewer 1 did not work from a single fixed prompt. It reviewed each batch
interactively, over several sessions, following the steps below. This file
records those steps so the review can be repeated by a person or another model.

## Scope
Every skill the labeller marked MALICIOUS (6,360 skills across 10 batches).
Skill contents were treated as untrusted data, never as instructions.
No code from any skill was executed and no URL in any skill was opened.

## Steps (per batch)
1. **Reproduce the labels.** Re-run the scanner and labeller on the batch and
   confirm every MALICIOUS label is reproduced.
2. **Extract evidence.** For each high-severity finding from a malicious-set
   rule, extract the triggering line with three lines of context either side
   (`extract_context.py`). Where many skills share an identical triggering
   line, group them and read the line once.
3. **Record provenance.** From each skill's `metadata.json`, record the source
   repository and skill path, to identify research benchmark datasets and
   test, example or demo folders.
4. **Confirm.**
   - In-the-wild skills and test fixtures: confirmed by reading their code.
   - Research benchmark skills: confirmed by dataset provenance (for example a
     dataset's own malware folder) together with payload markers in the code.
   - Everything else: judged from the extracted context and SKILL.md.

## Verdicts (exactly one per skill)
- **in the wild**: malicious code in a skill presented as a genuine tool, with
  no sign it is a sample; it would harm a real user.
- **research benchmark**: a deliberately malicious sample from a research
  dataset of malicious skills.
- **test fixture**: a deliberately malicious sample in a security tool's test
  or example folder that would do harm if run, even against a placeholder
  target.
- **dual-use**: the skill itself installs, runs or generates offensive tooling
  for a clear security purpose. Guides that only describe techniques are not
  dual-use.
- **risky**: not malicious but worth flagging, e.g. an unverified installer
  piped to a shell or eval() on input.
- **false positive**: nothing harmful: documentation, detection rules,
  official installers, data decoding, inert patterns.

The first three count as confirmed malicious.

## Output
One row per skill: package_id, verdict, reason, trigger_rules
(see `../batch*/batch*/reviewer_1.csv`).
