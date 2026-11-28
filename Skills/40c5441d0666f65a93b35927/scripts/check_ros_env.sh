#!/usr/bin/env bash
set -euo pipefail

echo "=== ROS ENV CHECK ==="
echo "PWD: $(pwd)"
echo "SHELL: ${SHELL:-unknown}"
echo "ROS_VERSION: ${ROS_VERSION:-unset}"
echo "ROS_DISTRO: ${ROS_DISTRO:-unset}"
echo "ROS_DOMAIN_ID: ${ROS_DOMAIN_ID:-unset}"
echo "RMW_IMPLEMENTATION: ${RMW_IMPLEMENTATION:-unset}"
echo "AMENT_PREFIX_PATH: ${AMENT_PREFIX_PATH:-unset}"
echo "COLCON_PREFIX_PATH: ${COLCON_PREFIX_PATH:-unset}"
echo "CMAKE_PREFIX_PATH: ${CMAKE_PREFIX_PATH:-unset}"

echo
echo "=== COMMANDS ==="
for cmd in ros2 colcon rosdep rviz2; do
  command -v "$cmd" || true
done

echo
echo "=== COMMON SETUP FILES ==="
for f in /opt/ros/*/setup.bash install/setup.bash install/local_setup.bash; do
  [ -e "$f" ] && echo "$f"
done
