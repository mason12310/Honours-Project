# Nav2 Checklist

Use this when navigation, localization, planning, or behavior-tree execution is failing.

## Lifecycle

- Run `ros2 lifecycle nodes`.
- Confirm expected nodes reach the active state.
- Check bringup order before changing planners or controllers.

## Actions

- Inspect `ros2 action list -t`.
- Confirm expected Nav2 action servers exist.
- If a goal times out, check lifecycle and TF before blaming the action server.

## Frames And Topics

- Check `/tf` and `/tf_static`.
- Confirm configured `map`, `odom`, and `base_link` style frames match observed names.
- Check `/map`, `/odom`, `/scan`, `/cmd_vel`, and relevant costmap topics.
- If localization appears alive but behavior is wrong, suspect TF disconnects or stale transforms.

## Parameters

- Confirm the intended Nav2 YAML is actually loaded.
- Check planner, controller, behavior-tree, and localization parameter namespaces.
- Confirm `use_sim_time` consistency across the stack.

## Costmaps And Localization

- Check local and global costmap topics exist.
- Check map server and localization nodes are active.
- If planners exist but robot does not move, inspect controller state and command topics before editing planners.

## Simulation vs Hardware

- If sim replay works but hardware does not, inspect clock, namespaces, TF, and controller interfaces separately.
- If hardware is present, avoid actuator commands unless explicitly requested.
