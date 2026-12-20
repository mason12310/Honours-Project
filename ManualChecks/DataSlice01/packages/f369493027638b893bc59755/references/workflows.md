# TikZ Constraint Harness Workflows

## 1. Text-to-TikZ

Use when the input is only natural language.

1. Extract a constraint list: objects, relations, geometry, style, text.
2. Query patterns: `python3 scripts/query_patterns.py "<task>" --top-k 8`.
3. Pick one local template from `templates/`.
4. Write Constraint IR before code.
5. Generate standalone TikZ with named nodes and centralized styles.
6. Compile with XeLaTeX.
7. Verify each constraint and write a QA note.

Success means the code compiles and the QA note accounts for every required constraint.

## 2. Reference Image Replication

Use when there is a target image or TeXample page.

1. Summarize the reference image in five layers: object, relation, geometry, style, text.
2. Identify the nearest TeXample family and template.
3. Avoid copying source blindly; reproduce the structure with attribution.
4. Generate TikZ, compile, render, and compare target vs candidate.
5. Repair largest constraint violations first: object omissions, topology, layout, labels, then style.

Success means the rendered candidate preserves the reference's semantic structure and main visual constraints, not pixel-perfect equality.

## 3. TikZ Revision

Use when a previous `.tex` exists and the user asks for local edits.

1. Read the previous TikZ and identify named nodes/styles.
2. Split constraints into `edit_constraints` and `unchanged_constraints`.
3. Patch only the smallest code region needed for the edit.
4. Recompile and inspect unchanged regions.
5. Report both edit success and preserved invariants.

Failure mode to avoid: redesigning the whole figure and accidentally breaking unrelated geometry or labels.

## 4. Multi-Agent Harness

Use these roles when the task is large enough to split, but keep final code ownership with the main agent.

1. Planner: extracts constraints and chooses candidate templates.
2. Template Retriever: searches TeXample pattern indexes and local templates.
3. Generator: writes first standalone TikZ draft.
4. Compiler: runs LaTeX and summarizes compile errors.
5. Visual Verifier: checks rendered output against constraints.
6. Repair Agent: proposes minimal patches for violated constraints.
7. Auditor: checks attribution, logs, and reproducibility.

Do not let agents independently redesign the same figure. Each role must pass a compact artifact: constraints, candidate code, log, violations, patch plan.

## 5. Benchmark Run

Use when evaluating LLM methods.

1. Lock model, temperature, prompt template, and max repair iterations.
2. For every case/method, save prompt, raw response, candidate.tex, compile.log, render artifact, metrics, and violations.
3. Never overwrite prior runs; create `runs/{run_id}/{method}/{case_id}/`.
4. Report CSR/RPR only after constraint-level audit.

## 6. QA Note Template

```text
Source pattern:
Compile status:
Target constraints checked:
Satisfied:
Violated:
Revision invariants:
Repairs applied:
Remaining risk:
Attribution:
```
