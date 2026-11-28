#!/usr/bin/env bash
set -euo pipefail

PKG=""
RUN_TESTS=0
EXTRA_ARGS=()

for arg in "$@"; do
  case "$arg" in
    --test)
      RUN_TESTS=1
      ;;
    *)
      if [ -z "$PKG" ]; then
        PKG="$arg"
      else
        EXTRA_ARGS+=("$arg")
      fi
      ;;
  esac
done

BUILD_ARGS=(--event-handlers console_direct+)

if [ -n "$PKG" ]; then
  echo "=== BUILD PACKAGE: $PKG ==="
  BUILD_ARGS+=(--packages-select "$PKG")
else
  echo "=== BUILD ALL ==="
fi

BUILD_ARGS+=("${EXTRA_ARGS[@]}")
colcon build "${BUILD_ARGS[@]}"

if [ "$RUN_TESTS" -eq 1 ]; then
  echo
  echo "=== TEST ==="
  TEST_ARGS=()
  if [ -n "$PKG" ]; then
    TEST_ARGS+=(--packages-select "$PKG")
  fi
  colcon test "${TEST_ARGS[@]}" --event-handlers console_direct+ || true
  colcon test-result --verbose || true
fi
