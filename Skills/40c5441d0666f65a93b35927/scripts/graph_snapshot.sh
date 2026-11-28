#!/usr/bin/env bash
set -euo pipefail

echo "=== ROS GRAPH SNAPSHOT ==="

echo
echo "--- NODES ---"
ros2 node list || true

echo
echo "--- TOPICS ---"
ros2 topic list -t || true

echo
echo "--- SERVICES ---"
ros2 service list -t || true

echo
echo "--- ACTIONS ---"
ros2 action list -t || true

echo
echo "--- LIFECYCLE NODES ---"
ros2 lifecycle nodes || true

echo
echo "--- DAEMON STATUS ---"
ros2 daemon status || true
