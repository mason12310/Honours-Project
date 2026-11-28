# ROS Debug Checklist

Use this when the failure is broad or still unclassified.

## Environment

- Confirm `ROS_DISTRO`, `ROS_VERSION`, `ROS_DOMAIN_ID`, and `RMW_IMPLEMENTATION`.
- Confirm `/opt/ros/<distro>/setup.bash` is sourced.
- Confirm the intended workspace overlay is sourced.
- Confirm `ros2`, `colcon`, and optionally `rosdep` are on `PATH`.
- If packages were just built, confirm the current shell sees the new overlay.

## Workspace Discovery

- Run `colcon list` if available.
- Inspect `package.xml`, `CMakeLists.txt`, `setup.py`, and `setup.cfg`.
- Verify whether the package is `ament_cmake`, `ament_python`, or mixed.
- Inspect `launch/`, `config/`, `params/`, `urdf/`, `xacro/`, `rviz/`, maps, and bags.
- Check whether the stack looks like sim-only, hardware bringup, Nav2, SLAM, MoveIt, or `ros2_control`.

## Package And Executable Reality Check

- Confirm the package actually exists in the repo and the current environment.
- Confirm the executable exists and is installed.
- Confirm the launch file is actually launching the executable you think it is.
- Distinguish executable name, node name, package name, and namespace.

## Launch / Namespace / Remap

- Check if the bug is a namespace mismatch before changing code.
- Check remaps and `--ros-args` handling.
- Check whether the parameter YAML is loaded from the path you expect.
- Check whether the YAML namespace matches the runtime namespace.

## Parameters

- Wrong YAML file path
- Wrong namespace in YAML
- Wrong parameter name
- Undeclared parameter
- Type mismatch from YAML parsing
- Launch file never loading the file you edited

## Live Graph

- `ros2 node list`
- `ros2 topic list -t`
- `ros2 service list -t`
- `ros2 action list -t`
- `ros2 node info <node>`
- `ros2 topic info <topic> -v`
- `ros2 param list <node>`

## Common Root Causes

- unsourced workspace
- wrong overlay order
- package built but not visible in shell
- wrong launch file
- wrong namespace or remap
- wrong parameter YAML or wrong namespace in YAML
- QoS mismatch
- missing or stale TF
- action/topic/service abstraction mismatch
- `use_sim_time` mismatch
- bag replay assumptions leaking into live checks

## Safe Editing Order

1. gather evidence
2. classify the fault family
3. propose the smallest fix
4. rebuild only affected packages
5. validate before broader edits
