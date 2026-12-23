"""Run SkillSieve layer 1 on every MalSkillBench skill and save the output.

Usage:
    python run_skillsieve_msb.py MALWARE_FOLDER BENIGN_FOLDER [--workers 4] [--extra "--json"]
        [--cmd "python -m skillsieve"]

MALWARE_FOLDER / BENIGN_FOLDER: folders whose immediate subfolders are skills
(each subfolder contains a SKILL.md).

Writes skillsieve_msb.jsonl (one line per skill) in the current folder.
Already-finished skills are skipped, so you can stop and restart it.
Nothing from the skills is executed by this script; it only calls
`skillsieve scan <skill> --max-layer 1`.
"""
import argparse
import json
import os
import shlex
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed

OUT = "skillsieve_msb.jsonl"


def skills_in(folder):
    out = []
    for name in sorted(os.listdir(folder)):
        p = os.path.join(folder, name)
        if os.path.isdir(p):
            out.append(p)
    return out


def run_one(split, path, extra, timeout, base):
    cmd = base + ["scan", path, "--max-layer", "1"] + extra
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           encoding="utf-8", errors="replace")
        rec = {"split": split, "skill": os.path.basename(path), "returncode": r.returncode}
        out = r.stdout
        start = out.find("{")
        try:
            d = json.loads(out[start:out.rfind("}") + 1]) if start >= 0 else None
        except ValueError:
            d = None
        if isinstance(d, dict):
            l1 = next((x for x in d.get("layer_results", []) if x.get("layer") == 1), {})
            det = l1.get("details", {}) or {}
            rec.update({"l1_verdict": l1.get("verdict"), "l1_score": det.get("score"),
                        "l1_threshold": det.get("threshold"), "final_verdict": d.get("final_verdict"),
                        "n_evidence": len(l1.get("evidence", []) or [])})
        else:
            rec.update({"l1_verdict": None, "stdout_tail": out[-3000:], "stderr": r.stderr[-2000:]})
        return rec
    except subprocess.TimeoutExpired:
        return {"split": split, "skill": os.path.basename(path), "returncode": None,
                "stdout": "", "stderr": "TIMEOUT"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("malware")
    ap.add_argument("benign")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--extra", default="", help='extra skillsieve options, e.g. "--json"')
    ap.add_argument("--cmd", default="skillsieve",
                    help='how to call SkillSieve, e.g. "python -m skillsieve" or the full path to skillsieve.exe')
    a = ap.parse_args()
    extra = shlex.split(a.extra)
    base = shlex.split(a.cmd, posix=False)
    base = [b.strip('"') for b in base]

    done = set()
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            for line in f:
                try:
                    d = json.loads(line)
                    done.add((d["split"], d["skill"]))
                except ValueError:
                    pass

    jobs = [("malware", p) for p in skills_in(a.malware)] + [("benign", p) for p in skills_in(a.benign)]
    todo = [(s, p) for s, p in jobs if (s, os.path.basename(p)) not in done]
    print(f"{len(jobs)} skills ({len(done)} already done, {len(todo)} to run)")

    with open(OUT, "a", encoding="utf-8") as out, ThreadPoolExecutor(a.workers) as ex:
        futs = [ex.submit(run_one, s, p, extra, a.timeout, base) for s, p in todo]
        for i, fut in enumerate(as_completed(futs), 1):
            out.write(json.dumps(fut.result(), ensure_ascii=False) + "\n")
            out.flush()
            if i % 100 == 0 or i == len(todo):
                print(f"  {i}/{len(todo)}")
    print(f"Done. Upload {OUT}")


if __name__ == "__main__":
    main()
