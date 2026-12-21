# Error Taxonomy and Repair Recipes

## 1. Compile/Syntax

Symptoms:

- Missing `\usetikzlibrary`.
- Unbalanced braces.
- Undefined control sequence.
- Package or engine mismatch.

Repair:

- Add only the missing library/package.
- Isolate the failing line from `compile.log`.
- Keep geometry unchanged while fixing syntax.

## 2. Object Omission or Hallucination

Symptoms:

- Required node/edge/legend element missing.
- Extra object not mentioned in the task.

Repair:

- Create an object table before patching.
- Add missing objects with stable node names.
- Remove hallucinated objects unless they serve a required relation.

## 3. Attribute Binding Error

Symptoms:

- Right object has wrong color, shape, fill, line width, or arrow style.

Repair:

- Move styles to named style definitions.
- Bind semantic roles to styles: `important/.style`, `muted/.style`, `data/.style`.

## 4. Spatial Relation Error

Symptoms:

- Wrong left/right/up/down relation.
- Misalignment, overlap, scale drift.
- Incorrect containment or branching direction.

Repair:

- Use `positioning`, `matrix`, `calc`, or explicit coordinate tables.
- Add anchors: `.east`, `.west`, `.north`, `.south`.
- Use invisible helper coordinates for complex routes.

## 5. Text/Label Error

Symptoms:

- Formula or label typo.
- Label attached to wrong object.
- Text overlaps line or shape.

Repair:

- Make labels separate nodes where possible.
- Use `anchor`, `pos`, `above/below`, and `fill=white, inner sep=1pt` for labels on edges.
- Keep long explanatory prose outside the figure.

## 6. Replication Similarity Failure

Symptoms:

- Semantic structure is roughly present but scale, density, or style differs.

Repair:

- Match bounding box and major axes first.
- Adjust object count and topology before color/style.
- Use target image as a constraint source, not as a pixel-perfect demand.

## 7. Revision Contamination

Symptoms:

- Requested edit succeeds but unrelated labels/positions/styles change.

Repair:

- Diff previous and candidate code.
- Patch smallest region.
- Recheck `unchanged_constraints`.
- Preserve existing node names and style names.

## Root Cause Lens

Most failures are not "TikZ syntax" failures. They are constraint-to-program projection failures: the model fails to map semantic constraints into named objects, coordinates, styles, and edit-local code regions.
