# Changelog

All notable changes to auto-experiment will be documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.1] - 2026-07-18

### Fixed
- **Bug #1: deterministic benchmarks now produce real verdicts.** Previously, `aggregate.py` returned `effect_size: null` and `verdict: "insufficient_data"` for benchmarks with zero variance (deterministic tools, static configs, exact computations), even when the mean difference was 100%. The script now uses relative difference (5% threshold) as a fallback when Cohen's d is mathematically undefined. The skill's `SKILL.md` documentation line *"when the measurement is deterministic, N=1 is enough"* is now actually implemented.

### Added
- `--lower-is-better` flag for `aggregate.py`. Without it, the script assumed all metrics were higher-is-better (e.g. accuracy, throughput), which gave inverted verdicts for latency, error rate, cost, and similar metrics. Pass `--lower-is-better <metric_name>` (repeatable) for correct verdict direction.
- `tests/test_aggregate.py` — regression test suite covering the deterministic-benchmark fix, direction handling, and backward compatibility.
- `skill_version` field in `evals/evals.json`.

### Changed
- `aggregate.py` now returns a richer comparison record: `effect_size` (Cohen's d), `mean_diff`, `rel_diff`, `deterministic` flag, and `primary_metric`/`primary_value` showing which signal drove the verdict.
- `aggregate.py` CLI uses `argparse` instead of positional argv. Old invocation `python3 aggregate.py results/` still works.
- Console output differentiates between deterministic and noisy measurements when printing verdicts.

## [1.0.0] - 2026-07-18

### Added
- Initial release.
- 5-phase experiment loop (Hypothesis → Benchmark → Execute → Analyze → Decide).
- `scripts/aggregate.py` — Cohen's d effect size, 95% CI, verdict classification.
- `scripts/benchmark-template.sh` — portable benchmark template with documented pitfalls.
- `scripts/parallel-runner.sh` — runner that spawns N benchmark runs across all variants.
- `assets/experiment-bible-template.md` — template for `experiment.md`.
- 6 evaluation triggers in `evals/evals.json` (3 should-trigger, 3 should-not-trigger).

[1.0.1]: #101---2026-07-18
[1.0.0]: #100---2026-07-18