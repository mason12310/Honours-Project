# Installation

## As a Hermes Agent skill

```bash
# Clone
git clone https://github.com/0-CYBERDYNE-SYSTEMS-0/auto-experiment.git

# Copy into Hermes skills directory
mkdir -p ~/.hermes/skills/quality
cp -r auto-experiment ~/.hermes/skills/quality/

# Restart Hermes — skill will be auto-discovered
```

Verify with:

```bash
ls ~/.hermes/skills/quality/auto-experiment/SKILL.md
```

## As a standalone toolkit (no agent integration)

```bash
git clone https://github.com/0-CYBERDYNE-SYSTEMS-0/auto-experiment.git
cd auto-experiment

# Optional: install gdate for ms-precision timing on macOS
brew install coreutils
```

That's it. No `pip install`, no `npm install`. Everything runs on Python 3 stdlib and bash.

## Verify it works

```bash
# Run the regression test suite
python3 tests/test_aggregate.py

# Should output: "✅ All 6 tests passed."
```

## Dependencies

| Dependency | Version | Required? | Why |
|-----------|---------|-----------|-----|
| Python | 3.6+ | Yes | Aggregation script |
| bash | 4+ | Yes | Benchmark + runner scripts |
| gdate (coreutils) | any | macOS only | Millisecond timing (BSD `date` is broken) |
| Standard Unix | any | Yes | `grep`, `sed`, `awk` for output parsing |

No Python packages. No node modules. No Docker. Just shell scripts and a single Python file using stdlib.