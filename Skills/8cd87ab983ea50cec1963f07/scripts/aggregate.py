#!/usr/bin/env python3
"""
Aggregate experiment results across multiple runs.

Usage: python aggregate.py <results_dir>

Reads all run-*.json files in the directory, computes per-variant stats,
effect size, and confidence intervals. Outputs aggregate.json.

Expected run file format:
{
  "variant": "control",
  "run_id": 1,
  "metrics": {"execution_time_ms": 450, "memory_mb": 128}
}
"""

import json
import sys
import os
import math
import glob
from pathlib import Path


def load_runs(results_dir):
    """Load all run-*.json files."""
    runs = []
    pattern = os.path.join(results_dir, "run-*.json")
    for path in sorted(glob.glob(pattern)):
        with open(path) as f:
            runs.append(json.load(f))
    return runs


def compute_stats(values):
    """Compute mean, stddev, count, standard error."""
    n = len(values)
    if n == 0:
        return None
    mean = sum(values) / n
    variance = sum((x - mean) ** 2 for x in values) / n
    stddev = math.sqrt(variance)
    se = stddev / math.sqrt(n) if n > 1 else 0
    return {
        "count": n,
        "mean": round(mean, 4),
        "stddev": round(stddev, 4),
        "se": round(se, 4),
        "ci_95_low": round(mean - 1.96 * se, 4),
        "ci_95_high": round(mean + 1.96 * se, 4)
    }


def cohens_d(values_a, values_b):
    """Compute Cohen's d effect size between two groups.

    Returns a dict with two keys:
      - 'cohens_d': standard Cohen's d (float or None if pooled_std == 0)
      - 'mean_diff': raw difference of means (mean_a - mean_b)
      - 'rel_diff':  relative difference (mean_a - mean_b) / mean_b, or None if mean_b is 0
      - 'deterministic': True iff both groups had zero variance AND non-zero means
                         (the case where Cohen's d is undefined but a real effect exists)

    When pooled_std is zero (deterministic measurement), Cohen's d is mathematically
    undefined (division by zero). Returning None would tell the user 'insufficient
    data' even when the difference is 100%. Instead, we expose the raw mean
    difference and let the verdict logic use it as a fallback signal.
    """
    n1, n2 = len(values_a), len(values_b)
    if n1 == 0 or n2 == 0:
        return {"cohens_d": None, "mean_diff": None, "rel_diff": None, "deterministic": False}
    mean1 = sum(values_a) / n1
    mean2 = sum(values_b) / n2
    var1 = sum((x - mean1) ** 2 for x in values_a) / n1
    var2 = sum((x - mean2) ** 2 for x in values_b) / n2
    pooled_std = math.sqrt((var1 + var2) / 2)
    diff = mean1 - mean2
    rel = diff / mean2 if mean2 != 0 else None

    if pooled_std == 0:
        # Deterministic measurement: both groups have zero variance.
        # Cohen's d is undefined; report the raw difference instead.
        return {
            "cohens_d": None,
            "mean_diff": round(diff, 6),
            "rel_diff": round(rel, 6) if rel is not None else None,
            "deterministic": (mean1 != 0 or mean2 != 0),
        }
    return {
        "cohens_d": round(diff / pooled_std, 4),
        "mean_diff": round(diff, 6),
        "rel_diff": round(rel, 6) if rel is not None else None,
        "deterministic": False,
    }


def compute_verdict(effect, metric_name, direction="higher_is_better"):
    """Decide keep/discard based on Cohen's d + deterministic fallback.

    Returns a tuple of (verdict_string, primary_metric_key, primary_value).

    direction: "higher_is_better" (default) or "lower_is_better".
      For "lower_is_better" (e.g. latency, error rate, cost), a negative mean_diff
      (treatment < control) is an improvement; we flip the sign when interpreting
      the effect so the verdict direction stays intuitive.

    Rules:
      - If deterministic with non-zero mean difference: use relative difference.
        |rel_diff| >= 0.05 (5%) -> significant_improvement / significant_regression
        else                    -> no_significant_difference
      - If Cohen's d available:
        signed_d >  0.5  -> significant_improvement
        signed_d >  0.2  -> likely_improvement
        signed_d < -0.5  -> significant_regression
        signed_d < -0.2  -> likely_regression
        else             -> no_significant_difference
      - If neither available: insufficient_data
    """
    if effect is None:
        return ("insufficient_data", None, None)

    # Flip sign if lower_is_better so positive signed_* always means improvement.
    sign = 1 if direction == "higher_is_better" else -1

    if effect["deterministic"]:
        rel = effect["rel_diff"]
        if rel is None or rel == 0:
            return ("no_significant_difference", "rel_diff", 0.0)
        signed_rel = rel * sign
        # 5% threshold for deterministic comparisons (clearly distinguishable effect).
        if abs(rel) >= 0.05:
            verdict = "significant_improvement" if signed_rel > 0 else "significant_regression"
        else:
            verdict = "no_significant_difference"
        return (verdict, "rel_diff", rel)

    d = effect["cohens_d"]
    if d is None:
        return ("insufficient_data", None, None)
    signed_d = d * sign
    if signed_d > 0.5:
        return ("significant_improvement", "cohens_d", d)
    if signed_d > 0.2:
        return ("likely_improvement", "cohens_d", d)
    if signed_d < -0.5:
        return ("significant_regression", "cohens_d", d)
    if signed_d < -0.2:
        return ("likely_regression", "cohens_d", d)
    return ("no_significant_difference", "cohens_d", d)


def aggregate(results_dir, metric_directions=None):
    """Main aggregation logic.

    metric_directions: optional dict mapping metric_name -> "higher_is_better" |
                       "lower_is_better". Defaults to higher_is_better for any
                       metric not listed. For latency/cost/error metrics, pass
                       {"latency_ms": "lower_is_better", ...} so the verdict
                       direction is correct.
    """
    if metric_directions is None:
        metric_directions = {}
    runs = load_runs(results_dir)
    if not runs:
        print("No run-*.json files found in", results_dir)
        sys.exit(1)

    # Group by variant
    variants = {}
    for run in runs:
        variant = run.get("variant", "unknown")
        if variant not in variants:
            variants[variant] = []
        variants[variant].append(run)

    # Collect all metric names
    metric_names = set()
    for run in runs:
        metrics = run.get("metrics", {})
        metric_names.update(metrics.keys())

    # Compute per-variant stats
    per_variant = {}
    for variant, variant_runs in variants.items():
        per_variant[variant] = {
            "run_count": len(variant_runs),
            "metrics": {}
        }
        for metric_name in metric_names:
            values = [r["metrics"].get(metric_name) for r in variant_runs
                      if metric_name in r.get("metrics", {})]
            values = [v for v in values if v is not None]
            if values:
                per_variant[variant]["metrics"][metric_name] = compute_stats(values)

    # Find control and treatments
    control_name = None
    treatment_names = []
    for name in variants.keys():
        if name.lower() in ("control", "baseline", "original"):
            control_name = name
        else:
            treatment_names.append(name)

    # Compute comparisons (control vs each treatment)
    comparisons = []
    if control_name and treatment_names:
        for treatment_name in treatment_names:
            for metric_name in metric_names:
                control_values = [r["metrics"][metric_name]
                                  for r in variants[control_name]
                                  if metric_name in r.get("metrics", {})]
                treatment_values = [r["metrics"][metric_name]
                                    for r in variants[treatment_name]
                                    if metric_name in r.get("metrics", {})]
                control_values = [v for v in control_values if v is not None]
                treatment_values = [v for v in treatment_values if v is not None]

                if not control_values or not treatment_values:
                    continue

                d = cohens_d(treatment_values, control_values)
                control_stats = compute_stats(control_values)
                treatment_stats = compute_stats(treatment_values)
                direction = metric_directions.get(metric_name, "higher_is_better")
                verdict, primary_metric, primary_value = compute_verdict(d, metric_name, direction)

                comparisons.append({
                    "control": control_name,
                    "treatment": treatment_name,
                    "metric": metric_name,
                    "effect_size": d["cohens_d"],
                    "mean_diff": d["mean_diff"],
                    "rel_diff": d["rel_diff"],
                    "deterministic": d["deterministic"],
                    "primary_metric": primary_metric,
                    "primary_value": primary_value,
                    "verdict": verdict,
                    "control_stats": control_stats,
                    "treatment_stats": treatment_stats
                })

    output = {
        "total_runs": len(runs),
        "variants": list(variants.keys()),
        "per_variant": per_variant,
        "comparisons": comparisons,
        "metrics_tested": list(metric_names)
    }

    output_path = os.path.join(results_dir, "aggregate.json")
    with open(output_path, "w") as f:
        json.dump(output, f, indent=2)

    print(f"Aggregated {len(runs)} runs across {len(variants)} variants.")
    print(f"Output written to {output_path}")

    # Print summary
    for comp in comparisons:
        print(f"\n{comp['treatment']} vs {comp['control']} ({comp['metric']}):")
        if comp["deterministic"]:
            print(f"  Deterministic measurement (zero variance)")
            print(f"  Relative diff: {comp['rel_diff']} ({comp['mean_diff']} absolute)")
        else:
            print(f"  Effect size (Cohen's d): {comp['effect_size']}")
        print(f"  Verdict: {comp['verdict']}")
        print(f"  Control mean: {comp['control_stats']['mean']} ±{comp['control_stats']['stddev']}")
        print(f"  Treatment mean: {comp['treatment_stats']['mean']} ±{comp['treatment_stats']['stddev']}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Aggregate experiment results.")
    parser.add_argument("results_dir", help="Directory containing run-*.json files")
    parser.add_argument(
        "--lower-is-better",
        action="append",
        default=[],
        metavar="METRIC",
        help="Metric where lower values are better (e.g. latency, error_rate). "
             "Repeat for multiple metrics: --lower-is-better latency_ms --lower-is-better cost_usd",
    )
    args = parser.parse_args()
    metric_directions = {m: "lower_is_better" for m in args.lower_is_better}
    aggregate(args.results_dir, metric_directions)
