# Experiment: <name>

## Hypothesis
<What change do we believe will improve the metric?

Example: "Switching from JSON to MessagePack serialization will reduce API latency by 30% because the payload is smaller and parsing is faster."

## Metric
- **Name:** <metric_name>
- **Unit:** <ms | MB | % | rps | score>
- **Direction:** <lower_is_better | higher_is_better>
- **Baseline:** <current measured value>

## Design
- **Variants:** <number> (control + N treatments)
- **Runs per variant:** <number> (min 3, ideally 5-10)
- **Control:** <description of baseline>
- **Treatment(s):**
  - <Treatment 1: what changes?>
  - <Treatment 2: what changes?>

## Benchmark
<How we measure. Include the benchmark script location and any setup required.

Example: `benchmark.sh` runs the API endpoint 100 times and outputs `METRIC latency_ms=X`.

## Results
<To be filled after execution. Include per-variant means and final verdict.

| Variant | Mean | Stddev | Effect Size | Verdict |
|---------|------|--------|-------------|---------|
| Control | ...  | ...    | —           | —       |
| Treatment 1 | ... | ... | ... | ... |

## Decision
<keep | discard | modify | scale>

- **keep:** The change is real and positive. Commit and document.
- **discard:** The change is noise or regression. Revert.
- **modify:** Results suggest a different hypothesis. Form a new one.
- **scale:** Test worked locally. Now test at scale or under different conditions.

## Notes
<Any observations, anomalies, or ideas for follow-up experiments.
