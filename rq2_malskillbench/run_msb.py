"""Run our scanner + labeller on the MalSkillBench release (malware and benign splits).

Reads files only; executes nothing from the benchmark.
Usage: python run_msb.py <tools_dir> <skills_root> <out_csv>
"""
import csv
import sys
from pathlib import Path

tools_dir, skills_root, out_csv = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
sys.path.insert(0, tools_dir)
import skill_audit as sa  # noqa: E402
import rule_label as rl  # noqa: E402

rows = []
for split in ("malware", "benign"):
    for d in sorted((skills_root / split).iterdir()):
        if not d.is_dir():
            continue
        findings = []
        try:
            for sr in sa.discover(d):
                sa.audit_skill(sr, findings)
            if not findings and not (d / "SKILL.md").exists():
                sa.audit_skill(d, findings)
        except Exception as exc:  # record, never crash the run
            findings.append({"rule": "SCAN-ERROR", "severity": "info", "message": str(exc)})
        label, reasons = rl.label_package(findings)
        rows.append([split, d.name, label, ";".join(reasons), len(findings)])

with open(out_csv, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["split", "skill", "label", "reasons", "n_findings"])
    w.writerows(rows)
print("done", len(rows))
