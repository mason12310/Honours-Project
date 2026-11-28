# QoS Checklist

Use this when a topic exists but message delivery is missing, partial, or subscriber-specific.

## Compatibility Questions

- Are publisher and subscriber reliability settings compatible?
- Is one side expecting `reliable` while the other is effectively `best_effort` or sensor-data style?
- Does the subscriber expect transient-local durability for latched-like behavior?
- Is queue depth too small for bursty traffic?

## Practical Checks

- Run `ros2 topic info <topic> -v`.
- Compare publisher and subscriber QoS details rather than only topic existence.
- Check whether replayed traffic behaves differently from live traffic.

## Common Failure Patterns

- topic visible but no useful traffic
- one subscriber works, another does not
- sensor stream appears in CLI but not in application node
- bag replay appears alive but downstream consumers stay idle
- latched-like config topic expected but durability is wrong

## Fix Strategy

Prefer the smallest fix:

- align reliability
- align durability
- align queue depth
- use a subscriber profile appropriate for sensor traffic
- document QoS expectations in launch or params if they are operationally important
