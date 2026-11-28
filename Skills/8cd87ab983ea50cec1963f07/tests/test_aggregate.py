#!/usr/bin/env python3
"""
Regression tests for aggregate.py.

Covers:
  - Bug #1 (deterministic benchmarks): Cohen's d is undefined when pooled_std == 0,
    but the verdict must still reflect real mean differences.
  - Direction handling: lower_is_better vs higher_is_better.
  - Backward compatibility: existing callers without --lower-is-better still work.

Run: python tests/test_aggregate.py
Exit code: 0 on success, non-zero on failure.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "aggregate.py")


def write_run(path, variant, metric_name, value):
    with open(path, "w") as f:
        json.dump({"variant": variant, "metrics": {metric_name: value}}, f)


def setup_results_dir(tmpdir, control_val, treatment_val, n=5, noise=0, metric_name="m"):
    """Write n run files per variant. Deterministic when noise=0.

    Files use the 'run-NNN.json' naming convention emitted by parallel-runner.sh.
    """
    results_dir = os.path.join(tmpdir, "results")
    os.makedirs(results_dir, exist_ok=True)
    import random
    random.seed(42)
    for i in range(n):
        cv = control_val + (random.gauss(0, noise) if noise else 0)
        tv = treatment_val + (random.gauss(0, noise) if noise else 0)
        write_run(os.path.join(results_dir, f"run-{i:03d}-c.json"), "control", metric_name, round(cv, 3))
        write_run(os.path.join(results_dir, f"run-{i:03d}-t.json"), "treatment-1", metric_name, round(tv, 3))
    return results_dir


def run_aggregate(results_dir, lower_is_better=False):
    cmd = ["python3", SCRIPT, results_dir]
    if lower_is_better:
        cmd += ["--lower-is-better", "m"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"aggregate.py failed: {r.stderr}")
    return r.stdout


def assert_contains(haystack, needle, case_name):
    if needle not in haystack:
        print(f"FAIL [{case_name}]: expected '{needle}' in output")
        print("--- output ---")
        print(haystack)
        sys.exit(1)
    print(f"  ✓ [{case_name}] contains '{needle}'")


def assert_not_contains(haystack, needle, case_name):
    if needle in haystack:
        print(f"FAIL [{case_name}]: did NOT expect '{needle}' in output")
        print("--- output ---")
        print(haystack)
        sys.exit(1)


def test_deterministic_lower_is_better_improvement():
    """Bug #1 repro: treatment < control on latency → must report improvement."""
    with tempfile.TemporaryDirectory() as tmp:
        rd = setup_results_dir(tmp, 100, 80)
        out = run_aggregate(rd, lower_is_better=True)
    assert_contains(out, "Verdict: significant_improvement", "deterministic+lower_better+improvement")
    assert_contains(out, "Deterministic measurement", "deterministic flag surfaced")
    assert_not_contains(out, "insufficient_data", "no spurious 'insufficient_data'")


def test_deterministic_lower_is_better_regression():
    """treatment > control on latency → must report regression."""
    with tempfile.TemporaryDirectory() as tmp:
        rd = setup_results_dir(tmp, 100, 130)
        out = run_aggregate(rd, lower_is_better=True)
    assert_contains(out, "Verdict: significant_regression", "deterministic+lower_better+regression")


def test_deterministic_identical_means():
    """Same value on both sides → no significant difference (not 'insufficient_data')."""
    with tempfile.TemporaryDirectory() as tmp:
        rd = setup_results_dir(tmp, 100, 100)
        out = run_aggregate(rd, lower_is_better=True)
    assert_contains(out, "Verdict: no_significant_difference", "identical means")


def test_noisy_higher_is_better_default():
    """Default direction (higher_is_better), real Cohen's d path, improvement."""
    with tempfile.TemporaryDirectory() as tmp:
        rd = setup_results_dir(tmp, 100, 110, noise=5)
        out = run_aggregate(rd)
    assert_contains(out, "Effect size (Cohen's d):", "Cohen's d reported")
    assert_contains(out, "Verdict: significant_improvement", "noisy+higher_better+improvement")


def test_noisy_lower_is_better_improvement():
    """lower_is_better flips sign: treatment < control must report improvement."""
    with tempfile.TemporaryDirectory() as tmp:
        rd = setup_results_dir(tmp, 100, 80, noise=5)
        out = run_aggregate(rd, lower_is_better=True)
    assert_contains(out, "Effect size (Cohen's d):", "Cohen's d reported")
    assert_contains(out, "Verdict: significant_improvement", "noisy+lower_better+improvement (sign flipped)")


def test_backward_compat_no_flag():
    """Calling without --lower-is-better still works (defaults to higher_is_better)."""
    with tempfile.TemporaryDirectory() as tmp:
        rd = setup_results_dir(tmp, 100, 80)
        # No flag: with default higher_is_better, 80 < 100 is a regression.
        # This is intentional — old callers get old default behavior.
        out = run_aggregate(rd)
    assert_contains(out, "Verdict: significant_regression", "backward-compat default behavior")


def main():
    print("Running aggregate.py regression tests...\n")
    tests = [
        test_deterministic_lower_is_better_improvement,
        test_deterministic_lower_is_better_regression,
        test_deterministic_identical_means,
        test_noisy_higher_is_better_default,
        test_noisy_lower_is_better_improvement,
        test_backward_compat_no_flag,
    ]
    for t in tests:
        print(f"▶ {t.__doc__.splitlines()[0]}")
        t()
        print()
    print(f"✅ All {len(tests)} tests passed.")


if __name__ == "__main__":
    main()