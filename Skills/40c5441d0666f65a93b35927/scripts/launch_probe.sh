#!/usr/bin/env bash
set -euo pipefail

PKG="${1:-}"
LAUNCH_FILE="${2:-}"

echo "=== INSTALLED PACKAGES ==="
ros2 pkg list | sort | head -n 200 || true

echo
echo "=== LAUNCH FILE DISCOVERY IN REPO ==="
find . \( -name "*.launch.py" -o -name "*.launch.xml" -o -name "*.launch.yaml" \) | sort

if [ -n "$PKG" ] && [ -n "$LAUNCH_FILE" ]; then
  echo
  echo "=== SHOW LAUNCH ARGS: $PKG $LAUNCH_FILE ==="
  ros2 launch "$PKG" "$LAUNCH_FILE" --show-args || true
fi
