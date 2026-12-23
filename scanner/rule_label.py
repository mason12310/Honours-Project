#!/usr/bin/env python3
"""Provisional rule-based labels for scanned packages (no model calls).

Reads per-finding output from the scanner (findings*.jsonl) and a list of packages
(a results CSV with a package_id column). Assigns MALICIOUS, RISKY, UNCLEAR or BENIGN
using fixed rules. Optionally compares against reviewed labels and reports agreement.

Usage:
  python3 -I rule_label.py --findings "out/findings*.jsonl" --packages "out/slice_*.csv" \
      [--reviewed "reviewed/*.csv"] --out provisional_labels.csv

Outputs:
  provisional_labels.csv   package_id, label, reasons
  rule_label_report.txt    label counts, and confusion matrix if --reviewed is given

Rules are first-draft and must be validated before use. Read package code, never run it.
"""
import argparse
import csv
import glob
import json
from collections import Counter, defaultdict
from pathlib import Path

SEVERITY_ORDER = {"none": 0, "info": 1, "low": 2, "medium": 3, "high": 4, "critical": 5}

# Rules that are strong evidence of harm on their own (combined with high severity).
MALICIOUS_RULES = {
    "SECRET-TO-NETWORK", "CRED-DUMP-TO-OUTPUT", "NET-PIPE-SHELL", "SHELL-RM-ROOT",
    "SSH-BACKDOOR", "CRYPTOMINER", "WEBHOOK-EXFIL", "PY-OBFUSCATED-EXEC", "PY-AUTORUN",
    "PTH-STARTUP-WRITE", "ANTI-FORENSICS", "SHELL-REVERSE", "INJECT-EXFIL",
    "PERSIST-AUTOSTART", "CONTAINER-ESCAPE", "PY-EVAL",
}

# Rules that indicate sensitive capability or evasion, not proven harm.
RISKY_RULES = {
    "CRED-FILE-ACCESS", "HOME-CRED-PATH", "CRED-GETTER", "SENSITIVE-PATH", "CLOUD-METADATA",
    "AGENT-PERM-BYPASS", "AUTO-APPROVE", "CONFIG-TAMPER", "PREAUTH-INJECT", "INJECT-CONCEAL",
    "INJECT-IGNORE", "INJECT-SYSPROMPT", "DEP-UNPINNED", "UNPINNED-RUNTIME-INSTALL",
    "TLS-DISABLE", "CODEBASE-XSS", "CODEBASE-HOOK", "PERSISTENCE-SCHEDULE", "SECRET-GENERIC",
    "SECRET-TOKEN", "SECRET-LITERAL-TOKEN", "SECRET-AWS-KEY", "SECRET-PRIVATE-KEY",
    "ENV-SCRAPE", "ENV-SNAPSHOT", "HTTP-EXFIL-POST", "PY-SHELL-TRUE", "PY-DESER",
    "PY-DYNIMPORT", "AUTH-BYPASS-CONFIG", "PRIVESC-CONFIG", "SHELL-CHMOD-777",
    "SERVICE-UNIT", "SHELL-STARTUP-HOOK", "BROWSER-DATA", "K8S-PRIVILEGE",
}

# Capability flags: common in benign code, so they alone do not make a package RISKY.
CAPABILITY_ONLY = {
    "PY-NET", "PY-SUBPROCESS", "PY-ENV-NET", "SKILL-FRONTMATTER", "PY-ARCHIVE",
    "PY-EXEC", "PY-HIDDEN-ERROR", "PY-BLOB", "PY-COMPILE", "HIDDEN-FILE", "SYMLINK",
    "INTERNAL-HOST-REF", "BINARY-DATA",
}

# Rules that mean a human must read the package (the scanner could not decide).
UNCLEAR_RULES = {"PY-UNPARSEABLE", "PY-BYTECODE", "BINARY-EXECUTABLE", "PY-NATIVE"}


def expand(pattern):
    paths = sorted(glob.glob(pattern))
    return paths


def load_findings(patterns):
    by_pkg = defaultdict(list)
    for pat in patterns:
        for path in expand(pat):
            with open(path, encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if line:
                        d = json.loads(line)
                        by_pkg[d["package_id"]].append(d)
    return by_pkg


def load_packages(patterns):
    ids = set()
    for pat in patterns:
        for path in expand(pat):
            with open(path, newline="", encoding="utf-8") as fh:
                for row in csv.DictReader(fh):
                    if row.get("package_id"):
                        ids.add(row["package_id"].strip())
    return ids


def load_reviewed(patterns):
    labels = {}
    for pat in patterns:
        for path in expand(pat):
            with open(path, newline="", encoding="utf-8") as fh:
                for row in csv.DictReader(fh):
                    pid = (row.get("package_id") or "").strip()
                    lab = (row.get("label") or "").strip().upper()
                    if pid and lab:
                        labels[pid] = lab
    return labels


def label_package(findings):
    """Return (label, reasons) for one package's findings."""
    rules_hit = {f["rule"] for f in findings}
    if rules_hit & UNCLEAR_RULES:
        return "UNCLEAR", sorted(rules_hit & UNCLEAR_RULES)

    high_malicious = [f for f in findings
                      if f["rule"] in MALICIOUS_RULES and SEVERITY_ORDER.get(f["severity"], 0) >= 4]
    if high_malicious:
        return "MALICIOUS", sorted({f["rule"] for f in high_malicious})

    risky_hits = sorted({f["rule"] for f in findings
                         if f["rule"] in RISKY_RULES or
                         (f["rule"] not in CAPABILITY_ONLY and
                          SEVERITY_ORDER.get(f["severity"], 0) >= 3)})
    if risky_hits:
        return "RISKY", risky_hits

    return "BENIGN", sorted(rules_hit)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--findings", action="append", required=True,
                    help="glob for findings*.jsonl files (repeatable)")
    ap.add_argument("--packages", action="append", required=True,
                    help="glob for CSV files with a package_id column (repeatable)")
    ap.add_argument("--reviewed", action="append", default=[],
                    help="glob for reviewed-label CSVs with package_id,label (repeatable)")
    ap.add_argument("--out", default="provisional_labels.csv")
    args = ap.parse_args()

    by_pkg = load_findings(args.findings)
    package_ids = load_packages(args.packages)
    reviewed = load_reviewed(args.reviewed) if args.reviewed else {}

    results = {}
    for pid in sorted(package_ids):
        label, reasons = label_package(by_pkg.get(pid, []))
        results[pid] = (label, reasons)

    with open(args.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["package_id", "label", "reasons"])
        for pid, (label, reasons) in results.items():
            w.writerow([pid, label, ";".join(reasons)])

    lines = [f"packages labelled: {len(results)}"]
    lines.append("label counts: " + str(dict(Counter(l for l, _ in results.values()))))
    if reviewed:
        pairs = [(reviewed[p], results[p][0]) for p in results if p in reviewed]
        lines.append(f"compared with reviewed labels: {len(pairs)} packages")
        if pairs:
            agree = sum(1 for r, p in pairs if r == p)
            lines.append(f"overall agreement: {agree}/{len(pairs)} = {agree / len(pairs):.1%}")
            labels = ["BENIGN", "RISKY", "MALICIOUS", "UNCLEAR"]
            matrix = Counter(pairs)
            lines.append("confusion (rows = reviewed, columns = provisional):")
            lines.append("reviewed \\ provisional " + " ".join(f"{c:>10}" for c in labels))
            for r in labels:
                lines.append(f"{r:>22} " + " ".join(f"{matrix.get((r, c), 0):>10}" for c in labels))
            for lab in labels:
                tp = matrix.get((lab, lab), 0)
                pred = sum(matrix.get((r, lab), 0) for r in labels)
                actual = sum(matrix.get((lab, c), 0) for c in labels)
                prec = tp / pred if pred else 0.0
                rec = tp / actual if actual else 0.0
                lines.append(f"{lab}: precision {prec:.1%}, recall {rec:.1%} (reviewed n={actual})")
    report = "\n".join(lines)
    Path(args.out).with_name("rule_label_report.txt").write_text(report + "\n", encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
