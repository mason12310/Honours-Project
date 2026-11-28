#!/bin/bash
# Benchmark template for auto-experiment
# Usage: ./benchmark.sh <variant_dir>
# The variant directory contains the code/config to benchmark

VARIANT_DIR="$1"
if [ -z "$VARIANT_DIR" ] || [ ! -d "$VARIANT_DIR" ]; then
  echo "Usage: $0 <variant_dir>" >&2
  exit 1
fi

cd "$VARIANT_DIR" || exit 1

# --- TIMING HELPER ---
# macOS BSD `date` has no nanosecond support — `date +%s%N` returns literal "N".
# Use gdate (Homebrew coreutils) for millisecond precision, or fall back to
# Python which is universal. The if-then-else makes the script portable.
if command -v gdate >/dev/null 2>&1; then
  NOW_MS() { gdate +%s%3N; }
else
  NOW_MS() { python3 -c "import time; print(int(time.time()*1000))"; }
fi

# --- WARMUP ---
# Run once to warm caches, don't measure
# Example: node warmup.js >/dev/null 2>&1

# --- MEASUREMENT ---
# Run your actual test here
# Output MUST include at least one line: METRIC <name>=<numeric_value>
#
# Output-parsing pitfalls (hard-won from real runs):
#  - `grep -c` returns multiline output if stderr mixes with stdout — always
#    pipe through `head -1 | tr -d '\n'` before passing to integer math.
#  - `tr -d ':1'` is dangerous for parsing decimals — it eats leading 1s
#    (`1.78` becomes `.78`). Use `sed 's/:1$//'` to strip a known suffix,
#    never `tr -d` on a multi-character pattern. Better: use Python regex
#    in a heredoc with env vars passed via `export`, not shell interpolation.
#  - When parsing JSON output, prefer `jq` over regex. When parsing plain
#    output, prefer `sed` over `tr`.
#  - When the tool's output format changes between versions, PIN the version
#    in the benchmark (e.g. `npx tool@0.6.81`). Pinning to `@latest` can
#    silently break the parser when a new version ships different output.

# Example for timing:
# START=$(NOW_MS)
# node test.js
# END=$(NOW_MS)
# DURATION=$((END - START))
# echo "METRIC execution_time_ms=$DURATION"

# Example for accuracy:
# RESULT=$(python evaluate.py)
# echo "METRIC accuracy=$RESULT"

# Example for throughput:
# RESULT=$(./benchmark --throughput)
# echo "METRIC throughput_rps=$RESULT"

echo "METRIC example=0"
exit 0
