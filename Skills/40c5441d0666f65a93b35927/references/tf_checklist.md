# TF Checklist

Use this when localization, perception, navigation, or sensor fusion is inconsistent.

## Frame Reality Check

- Identify the expected frame chain before changing code.
- Compare configured frame IDs with observed frame IDs.
- Look for misspellings, duplicated frames, or mixed conventions.

## Transform Availability

- Check whether the transform is missing, stale, or disconnected.
- Distinguish static vs dynamic transform expectations.
- If the topic exists but data is stale, inspect timing and publisher health before editing consumers.

## Launch And Config

- Verify the launch file is loading the correct parameter YAML.
- Check whether frame IDs are overridden in launch, not only in YAML.
- Confirm namespace changes did not silently alter frame assumptions.

## Bag Replay

- Compare replayed frame IDs with live expectations.
- Check `/clock` and `use_sim_time`.
- Distinguish missing transforms from replay timing or QoS issues.

## Common Causes

- frame ID typo
- duplicate publishers
- stale transform publisher
- static transform missing
- frame disconnected by namespace or bag assumptions
