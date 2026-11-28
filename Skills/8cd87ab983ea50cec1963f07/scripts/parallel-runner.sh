#!/bin/bash
# Parallel benchmark runner for auto-experiment
# Usage: ./parallel-runner.sh <experiment_dir> [runs_per_variant]
#
# Spawns parallel benchmark runs across all variants in the experiment.
# Creates results/run-*.json for each run.

EXPERIMENT_DIR="${1:-.}"
RUNS_PER_VARIANT="${2:-3}"
BENCHMARK_SCRIPT="${EXPERIMENT_DIR}/benchmark.sh"
RESULTS_DIR="${EXPERIMENT_DIR}/results"
VARIANTS_DIR="${EXPERIMENT_DIR}/variants"

if [ ! -f "$BENCHMARK_SCRIPT" ]; then
  echo "Error: benchmark.sh not found in $EXPERIMENT_DIR" >&2
  exit 1
fi

if [ ! -d "$VARIANTS_DIR" ]; then
  echo "Error: variants/ directory not found in $EXPERIMENT_DIR" >&2
  exit 1
fi

mkdir -p "$RESULTS_DIR"

run_id=0
for variant in "$VARIANTS_DIR"/*; do
  [ -d "$variant" ] || continue
  variant_name=$(basename "$variant")

  for ((i=1; i<=RUNS_PER_VARIANT; i++)); do
    run_id=$((run_id + 1))
    run_file="${RESULTS_DIR}/run-$(printf "%03d" $run_id).json"

    echo "Running variant=$variant_name run=$i ..."

    # Run benchmark and capture output
    output=$(bash "$BENCHMARK_SCRIPT" "$variant" 2>&1)
    exit_code=$?

    # Parse METRIC lines from output
    metrics_json="{}"
    while IFS= read -r line; do
      if [[ "$line" =~ ^METRIC[[:space:]]+([^=]+)=(.+)$ ]]; then
        metric_name="${BASH_REMATCH[1]}"
        metric_value="${BASH_REMATCH[2]}"
        # Validate numeric
        if [[ "$metric_value" =~ ^-?[0-9]+\.?[0-9]*$ ]]; then
          metrics_json=$(echo "$metrics_json" | python3 -c "
import sys, json
m = json.load(sys.stdin)
m['$metric_name'] = $metric_value
print(json.dumps(m))
" 2>/dev/null || echo "$metrics_json")
        fi
      fi
    done <<< "$output"

    # Write result file
    cat > "$run_file" <<EOF
{
  "variant": "$variant_name",
  "run_id": $run_id,
  "run_in_variant": $i,
  "exit_code": $exit_code,
  "metrics": $metrics_json,
  "raw_output": $(echo "$output" | python3 -c 'import json, sys; print(json.dumps(sys.stdin.read()))' 2>/dev/null || echo '""')
}
EOF

    echo "  -> ${run_file}"
  done
done

echo ""
echo "Done. $run_id total runs saved to ${RESULTS_DIR}/"
