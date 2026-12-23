"""Unique-content counts for the paper (questions 1 and 2).

Usage:
    python unique_counts.py GITSKILLS_CACHE final_verdicts.csv [PACKAGES_FOLDER ...]

GITSKILLS_CACHE  the mvaccargiu___gitskills folder in the Hugging Face cache
final_verdicts.csv  the RQ3 verdicts (6,360 rows)
PACKAGES_FOLDER  optional: one or more zip files, or folders containing zips or
                 extracted packages. metadata.json is read straight from the zips.

Without PACKAGES_FOLDER it answers question 1 only.
"""
import csv
import glob
import io
import zipfile
import json
import os
import sys
from collections import Counter

import pyarrow as pa
import pyarrow.compute as pc

MALICIOUS = {"in the wild", "research benchmark", "test fixture"}
COLS = ["repo_full_name", "path", "file_sha", "dedup_primary", "content_fetched", "has_scripts"]


def read_arrow(f):
    try:
        with pa.memory_map(f) as src:
            return pa.ipc.open_stream(src).read_all()
    except pa.ArrowInvalid:
        with pa.memory_map(f) as src:
            return pa.ipc.open_file(src).read_all()


def is1(col):
    """True where a 0/1 flag column equals 1, whether stored as text or number."""
    return pc.equal(pc.cast(col, pa.string()), "1")


def load_artifacts(root):
    files = sorted(glob.glob(os.path.join(root, "artifacts", "**", "*.arrow"), recursive=True))
    if not files:
        sys.exit("No artifacts/*.arrow files found")
    parts = []
    for f in files:
        t = read_arrow(f)
        parts.append(t.select([c for c in COLS if c in t.column_names]))
        del t
    return pa.concat_tables(parts)


def main():
    t = load_artifacts(sys.argv[1])
    n = t.num_rows
    shas = t["file_sha"]
    print("=== Question 1: does GitSkills count copies separately? ===")
    print(f"SKILL.md rows: {n:,}")
    print(f"Unique by file_sha: {pc.count_distinct(shas).as_py():,}")
    for col in ("dedup_primary", "content_fetched", "has_scripts"):
        if col in t.column_names:
            print(f"{col} = 1: {pc.sum(is1(t[col])).as_py():,}")
    both = pc.and_(is1(t["dedup_primary"]), is1(t["content_fetched"]))
    print(f"dedup_primary = 1 AND content_fetched = 1: {pc.sum(both).as_py():,}")
    print("(Compare these with the paper's 1,880,329 'skills with content'.)")

    if len(sys.argv) < 4:
        print("\nNo packages folder given, so question 2 is skipped.")
        return

    verdicts = {r["package_id"]: r["final_verdict"]
                for r in csv.DictReader(open(sys.argv[2], encoding="utf-8"))}
    loc = {}

    def take(raw):
        try:
            d = json.loads(raw)
        except ValueError:
            return
        sid = d.get("skill_id") if isinstance(d, dict) else None
        if sid in verdicts:
            loc[sid] = (d.get("repository"), d.get("skill_path"))

    def scan_zip(zf, depth=0):
        for name in zf.namelist():
            low = name.lower()
            if low.endswith("metadata.json"):
                take(zf.read(name))
            elif low.endswith(".zip") and depth < 2:
                try:
                    with zipfile.ZipFile(io.BytesIO(zf.read(name))) as inner:
                        scan_zip(inner, depth + 1)
                except zipfile.BadZipFile:
                    pass

    for item in sys.argv[3:]:
        if os.path.isfile(item) and item.lower().endswith(".zip"):
            zips = [item]
        else:
            zips = glob.glob(os.path.join(item, "**", "*.zip"), recursive=True)
            for m in glob.glob(os.path.join(item, "**", "metadata.json"), recursive=True):
                try:
                    take(open(m, "rb").read())
                except OSError:
                    pass
        for z in zips:
            print(f"Reading {os.path.basename(z)} ...")
            try:
                with zipfile.ZipFile(z) as zf:
                    scan_zip(zf)
            except zipfile.BadZipFile:
                print(f"  not a valid zip, skipped")
    print(f"\nFound metadata for {len(loc):,} of {len(verdicts):,} flagged skills")

    key_to_sha = {}
    repos = t["repo_full_name"].to_pylist()
    paths = t["path"].to_pylist()
    sha_list = shas.to_pylist()
    wanted = set(loc.values())
    for r, p, s in zip(repos, paths, sha_list):
        if (r, p) in wanted:
            key_to_sha[(r, p)] = s
    sha_of = {sid: key_to_sha.get(k) for sid, k in loc.items()}
    print(f"Matched to GitSkills rows: {sum(1 for v in sha_of.values() if v):,}")

    print("\n=== Question 2: unique SKILL.md contents ===")
    groups = {"Flagged (all)": set(verdicts),
              "Confirmed malicious": {k for k, v in verdicts.items() if v in MALICIOUS}}
    for v in ("in the wild", "research benchmark", "test fixture", "dual-use", "risky", "false positive"):
        groups[v] = {k for k, x in verdicts.items() if x == v}
    for name, ids in groups.items():
        got = [sha_of[i] for i in ids if sha_of.get(i)]
        print(f"{name}: {len(ids):,} skills, {len(got):,} matched, {len(set(got)):,} unique contents")


if __name__ == "__main__":
    main()
