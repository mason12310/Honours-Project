# Start gates API (stable for sibling skills)

Canonical module: `skills/issue-lane/scripts/start-gates.mjs`

Sibling skills (for example `issue-intake`) should import via their thin re-export `issue-intake/scripts/gates.mjs` or this path in a full catalog checkout.

## Exports

| Function | Purpose |
| -------- | ------- |
| `evaluateStartGates(issue, gateOptions, overlay)` | Structured gate errors (`code`, fields). `gateOptions`: `{ allowUnready?, allowHumanRequired? }` or CLI flag array |
| `normalizeGateOptions(gateOptions)` | Maps `--allow-unready` flags to structured options |
| `formatStartGateError(error, { style })` | Single human-readable line (`plain` or `lane`) |
| `formatStartGateErrors(errors, options)` | Map errors to messages |

## Overlay (`overlay.startGates`)

| Field | Type | Default when omitted |
| ----- | ---- | -------------------- |
| `requireLabels` | `string[]` | `['status:ready']` unless `--allow-unready` |
| `blockLabels` | `string[]` | merged with `['agent:needs-human', 'status:merged-dev']` unless `--allow-human-required` |
| `requirePriorityLabel` | `boolean` | `true` — set `false` to skip exactly-one `priority:P0`–`P3` check |

`requireLabels` **replaces** the default and must be a non-empty array — an empty
array is rejected (fail closed) rather than silently disabling the readiness gate;
use `--allow-unready` to skip the requirement for a single run. `blockLabels`
**merges** with the `agent:needs-human` / `status:merged-dev` safety floor, which
always blocks unless `--allow-human-required` is explicitly used for one run.

Lane attach uses repo overlay from `.issue-lane/repo.json` when present; `issue-intake` uses default lane gates for create-time validation.
