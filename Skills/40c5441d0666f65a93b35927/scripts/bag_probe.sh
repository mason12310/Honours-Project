#!/usr/bin/env bash
set -euo pipefail

BAG_DIR="${1:-}"

if [ -z "$BAG_DIR" ]; then
  echo "Usage: $0 <bag_dir>"
  exit 1
fi

echo "=== BAG PROBE ==="
ros2 bag info "$BAG_DIR"
