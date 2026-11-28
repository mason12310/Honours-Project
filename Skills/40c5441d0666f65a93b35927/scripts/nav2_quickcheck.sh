#!/usr/bin/env bash
set -euo pipefail

echo "=== NAV2 QUICK CHECK ==="

echo
echo "--- LIFECYCLE NODES ---"
ros2 lifecycle nodes || true

echo
echo "--- ACTIONS ---"
ros2 action list -t || true

echo
echo "--- COMMON NAV TOPICS ---"
for t in /tf /tf_static /map /odom /cmd_vel /goal_pose /plan /scan /local_costmap/costmap /global_costmap/costmap; do
  ros2 topic info "$t" -v 2>/dev/null || true
done

echo
echo "--- COMMON PARAM CHECKS ---"
for n in /amcl /controller_server /planner_server /bt_navigator /behavior_server /map_server; do
  ros2 param list "$n" 2>/dev/null || true
done
