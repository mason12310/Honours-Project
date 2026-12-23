# Scanner and labeller

- `skill_audit.py`: the static scanner (109 rules: Python AST rules, regular-expression
  rules applied per file kind, and file-level rules). It parses files and never executes
  or imports skill code. Each finding records rule, severity, file, line and a snippet;
  `SECRET-*` snippets are redacted.
- `scanner_rules.csv`: the 109 rules, each with the file kind it applies to, its severity, the label set it feeds and what it looks for.
- `rule_label.py`: the deterministic labeller that assigns UNCLEAR, MALICIOUS, RISKY or
  BENIGN to each skill from its findings (checked in that order; see the paper, RQ2).
