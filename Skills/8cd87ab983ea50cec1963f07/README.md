# auto-experiment

> Domain-agnostic experiment orchestration for systematically improving any measurable outcome.

A strategy layer for designing, running, and statistically evaluating A/B tests, parameter sweeps, and benchmark comparisons — across any domain where a numeric metric exists.

**Version:** 1.0.1
**License:** MIT
**Status:** Public, stable

## What it solves

You have two approaches to the same problem and you need to know which one wins. Or three system prompts and you want to pick the best. Or twelve config parameters and you need the optimal combination. "I think this is better" isn't enough.

**auto-experiment** gives you:

- A 5-phase loop (Hypothesis → Benchmark → Execute → Analyze → Decide) that doesn't get bored
- Benchmark scripts with documented pitfalls (BSD `date` returning literal `N`, `grep -c` mixing stderr into stdout, etc.)
- Statistical aggregation that handles both noisy and deterministic measurements correctly
- Cohen's d effect size + verdict classification (significant improvement / regression / no difference)

## Quick start

```bash
# 1. Clone
git clone https://github.com/0-CYBERDYNE-SYSTEMS-0/auto-experiment.git
cd auto-experiment

# 2. Set up an experiment workspace
mkdir -p experiments/my-test/variants/{control,treatment-1}
cp scripts/benchmark-template.sh experiments/my-test/benchmark.sh
# Edit benchmark.sh to measure YOUR thing. Must output: METRIC <name>=<value>

# 3. Run the experiment (3 runs per variant)
cd experiments/my-test
bash ../../scripts/parallel-runner.sh . 3

# 4. Aggregate results
# For metrics where LOWER is better (latency, cost, errors):
python3 ../../scripts/aggregate.py results/ --lower-is-better my_metric
# Otherwise (accuracy, throughput, conversion rate):
python3 ../../scripts/aggregate.py results/
```

## What you get

| File | Purpose |
|------|---------|
| `SKILL.md` | Full skill specification — when to use, 5-phase loop, anti-patterns, examples by domain |
| `scripts/benchmark-template.sh` | Shell template for new benchmark scripts (portable timing, pitfall annotations) |
| `scripts/aggregate.py` | Statistical aggregation: mean, stddev, Cohen's d, CI, verdict |
| `scripts/parallel-runner.sh` | Runner that spawns N benchmark runs across all variants and writes `results/run-NNN.json` |
| `assets/experiment-bible-template.md` | Template for `experiment.md` — the single source of truth for any experiment |
| `tests/test_aggregate.py` | Regression tests — run with `python3 tests/test_aggregate.py` |
| `evals/evals.json` | Trigger prompts and expected outputs (for skill-router agents) |

## The 5-phase loop

```
HYPOTHESIS → BENCHMARK → EXECUTE → ANALYZE → DECIDE → repeat
```

**HYPOTHESIS** — If you can't write a baseline `METRIC` line, the experiment is ill-defined. Stop and refine.
**BENCHMARK** — The measurement script is the heart of the experiment. Pin tool versions. Smoke-test on known input.
**EXECUTE** — Never run once. N=3 minimum, N=5–10 ideal. Spawn in parallel when variants are independent.
**ANALYZE** — Mean, stddev, effect size, confidence interval. If stddev > 20% of mean, you need more samples or a better metric.
**DECIDE** — Keep / Discard / Modify / Scale. Based on numbers, not vibes.

See `SKILL.md` for the full specification, anti-patterns, and the relationship to Pi's `autoresearch` extension.

## When NOT to use

- One-off fixes (no comparison needed)
- Subjective tasks with no numeric metric
- Single conversions with no A/B question
- Tasks where you can't define a measurable baseline

## Installation

No installation step required. The skill is a bundle of scripts and documentation that you clone and adapt. Dependencies:

- Python 3.6+ (stdlib only, no pip install)
- `bash` 4+ and standard Unix utilities (`grep`, `sed`, `awk`)
- For ms-precision timing on macOS: `brew install coreutils` (provides `gdate`)

If you're integrating this into the Hermes Agent skill system, copy the entire `auto-experiment/` directory into `~/.hermes/skills/quality/` and Hermes will auto-discover it.

## Running the tests

```bash
python3 tests/test_aggregate.py
```

All tests must pass before publishing a new version.

## Verdict rules

`aggregate.py` outputs one of:

- `significant_improvement` — keep it
- `likely_improvement` — promising, run more samples to confirm
- `no_significant_difference` — variants are equivalent for this metric
- `likely_regression` — concerning, run more samples
- `significant_regression` — discard
- `insufficient_data` — benchmark failed or too few runs

**Deterministic benchmarks** (same input → same output every time): Cohen's d is mathematically undefined (division by zero). Instead, the script uses the raw relative difference with a 5% threshold. This is the right behavior — a 20% speedup with zero variance is a real signal, not "insufficient data."

**Noisy benchmarks**: Standard Cohen's d with sign flipped for `--lower-is-better` metrics. d > 0.5 is significant improvement, d < -0.5 is significant regression.

## Changelog

- **1.0.1** — Fix Bug #1: `aggregate.py` now correctly handles deterministic benchmarks (zero variance). Added `--lower-is-better` flag for latency/cost/error metrics. Added regression test suite.
- **1.0.0** — Initial release.

## Contributing

Issues and PRs welcome. If you find a bug, please include the failing case as a test in `tests/test_aggregate.py` before submitting the fix.

## License

MIT — see `LICENSE`.