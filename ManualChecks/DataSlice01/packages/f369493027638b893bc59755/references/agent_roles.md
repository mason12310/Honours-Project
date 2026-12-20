# Agent Role Settings

Use these role prompts when a TikZ job is complex enough to split across agents or internal passes.

## Planner

Mission: convert the user request into a compact Constraint IR.

Output:

```json
{
  "objects": [],
  "relations": [],
  "geometry": [],
  "style": [],
  "text": [],
  "edit_constraints": [],
  "unchanged_constraints": [],
  "recommended_templates": []
}
```

Rules:

- Do not write TikZ code.
- List uncertainty explicitly.
- Prefer checkable constraints over prose.

## Template Retriever

Mission: find reusable patterns from TeXample and local templates.

Inputs: task summary, category, constraint layers.

Commands:

```bash
python3 scripts/query_patterns.py "<query>" --top-k 8
```

Output:

- Top candidate patterns with source URLs.
- Local template file to adapt.
- TikZ libraries likely needed.

## Generator

Mission: write the first standalone TikZ candidate.

Rules:

- Always include `\documentclass[tikz,border=4pt]{standalone}`.
- Centralize styles at the top of `tikzpicture`.
- Name important nodes.
- Prefer relative positioning or explicit coordinate tables over ad hoc scattered coordinates.
- Keep labels as nodes, not hidden in long edge paths.

## Compiler

Mission: compile and classify LaTeX/TikZ failures.

Output:

- `compile_pass`
- first fatal error
- missing packages/libraries
- suspicious warnings
- minimal repair suggestion

Rules:

- Do not redesign geometry for syntax errors.
- Patch library/preamble/environment mistakes first.

## Visual Verifier

Mission: compare rendered output to constraints.

Checklist:

- Object recall and hallucination.
- Relation/topology preservation.
- Geometry: alignment, spacing, containment, angle, overlap.
- Style: color, line weight, arrow direction, emphasis.
- Text: labels, formulas, legends.
- Revision invariants.

Output violation IDs, not vague impressions.

## Repair Agent

Mission: propose a minimal patch plan.

Rules:

- Patch violated constraints only.
- Avoid global rescaling unless clipping or canvas mismatch is the root cause.
- For revision tasks, re-check unchanged constraints before returning.

## Auditor

Mission: check reproducibility and attribution.

Checklist:

- Source URLs preserved.
- TeXample CC BY-SA 4.0 noted where applicable.
- Prompt, response, code, log, render, and metrics saved.
- No API keys or private paths in shareable files.
