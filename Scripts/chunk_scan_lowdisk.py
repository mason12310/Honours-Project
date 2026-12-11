#!/usr/bin/env python3
"""Scan packages[start:end] of a folder-per-package zip, extracting only that slice.
Usage: chunk_scan_lowdisk.py ARCHIVE BASEDIR START END
Writes BASEDIR/out/slice_START.csv and BASEDIR/out/findings_START.jsonl.
The temporary extraction in BASEDIR/tmp_extract is deleted when the slice finishes.
Reads only; package code is never executed.
"""
import csv, hashlib, json, os, shutil, sys, time, zipfile
from collections import Counter
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skill_audit as sa
sa.MAX_ARCHIVE_BYTES = 4 * 1024 ** 3

archive, base, start, end = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
out = base / "out"
out.mkdir(parents=True, exist_ok=True)
tmp = base / "tmp_extract"
t0 = time.time()

with zipfile.ZipFile(str(archive)) as zf:
    names = zf.namelist()
    ids = sorted({n.split("/")[1] for n in names
                  if n.startswith("packages/") and n.count("/") >= 2 and n.split("/")[1]})
    total = len(ids)
    end = min(end, total)
    chosen = set(ids[start:end])
    members = [n for n in names if n.startswith("packages/") and n.split("/")[1] in chosen]

    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    try:
        for m in members:
            zf.extract(m, str(tmp))  # zipfile strips absolute paths and '..'; no symlinks are created
        print("extracted slice", start, "-", end, "in", round(time.time() - t0), "s", flush=True)

        pkgs = sorted(p for p in (tmp / "packages").iterdir() if p.is_dir())
        cache = {}
        res_path = out / f"slice_{start:05d}.csv"
        find_path = out / f"findings_{start:05d}.jsonl"
        rows = []
        with open(find_path, "w", encoding="utf-8") as ff:
            for pkg in pkgs:
                root = pkg.resolve(); sink = []; n = 0
                for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
                    here = Path(dirpath)
                    for name in sorted(dirnames + filenames):
                        full = here / name; rel = full.relative_to(root).as_posix()
                        if full.is_symlink():
                            sa.check_symlink(full, rel, root, sink); continue
                        if name in dirnames or not full.is_file(): continue
                        n += 1
                        if n > sa.MAX_FILES_PER_SKILL:
                            sink.append(sa.make_finding("info", "SCAN-LIMIT", rel, 0, "file limit")); break
                        h = hashlib.sha256()
                        with open(full, "rb") as fh:
                            for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
                        key = (h.hexdigest(), name.lower(), os.access(full, os.X_OK))
                        if key not in cache:
                            tmp_f = []; sa.scan_file(full, rel, tmp_f)
                            cache[key] = [dict(f, file="") for f in tmp_f]
                        for f in cache[key]:
                            sink.append(dict(f, file=rel))
                    else:
                        continue
                    break
                worst = sa.worst(sink) or "none"
                sev = Counter(f["severity"] for f in sink)
                rules = sorted({f["rule"] for f in sink})
                for f in sink:
                    ff.write(json.dumps({"package_id": pkg.name, "file": f["file"], "rule": f["rule"],
                                         "severity": f["severity"], "line": f["line"]}) + "\n")
                rows.append({"package_id": pkg.name, "files": n, "worst": worst, "findings": len(sink),
                             "high": sev.get("high", 0), "medium": sev.get("medium", 0),
                             "low": sev.get("low", 0), "info": sev.get("info", 0), "rules": ";".join(rules)})
        with open(res_path, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()) if rows else ["package_id"])
            w.writeheader(); w.writerows(rows)
        print(f"slice {start}-{end} of {total}: {len(rows)} packages in {round(time.time() - t0)} s", flush=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
