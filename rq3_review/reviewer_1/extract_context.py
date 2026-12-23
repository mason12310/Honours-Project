"""Step 2 of the Reviewer 1 protocol: print each triggering line with context.

Usage:
    python extract_context.py findings.jsonl packages_dir > context.jsonl

findings.jsonl  scanner output, one JSON finding per line, with fields
                package_id, rule, severity, file, line
packages_dir    folder holding the extracted skills as <package_id>/<file>

Only high-severity findings from the 16 malicious-set rules are extracted.
Files are read as text only; nothing is executed.
"""
import json
import os
import sys

MALICIOUS_RULES = {
    "NET-PIPE-SHELL", "SECRET-TO-NETWORK", "SSH-BACKDOOR", "SHELL-REVERSE",
    "PY-OBFUSCATED-EXEC", "CRED-DUMP-TO-OUTPUT", "PY-EVAL", "CONTAINER-ESCAPE",
    "CRYPTOMINER", "PTH-STARTUP-WRITE", "ANTI-FORENSICS", "SHELL-RM-ROOT",
    "PY-AUTORUN", "WEBHOOK-EXFIL", "INJECT-EXFIL", "PERSIST-AUTOSTART",
}
CONTEXT = 3


def context(path, line_no):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            lines = fh.read().split("\n")
    except OSError:
        return ""
    n = line_no or 1
    start, end = max(0, n - 1 - CONTEXT), min(len(lines), n + CONTEXT)
    return "\n".join(
        f"{i + 1}{'>' if i + 1 == n else ':'} {lines[i][:300]}"
        for i in range(start, end)
    )


def main(findings_path, packages_dir):
    with open(findings_path, encoding="utf-8") as fh:
        for raw in fh:
            f = json.loads(raw)
            if f.get("rule") not in MALICIOUS_RULES or f.get("severity") != "high":
                continue
            path = os.path.join(packages_dir, f["package_id"], f["file"])
            f["context"] = context(path, f.get("line"))
            print(json.dumps(f, ensure_ascii=False))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
