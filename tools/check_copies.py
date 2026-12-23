"""Are the 214,680 has_scripts skills unique contents, or do they include copies?

Usage:
    python check_copies.py GITSKILLS_CACHE
"""
import glob
import os
import sys

import pyarrow as pa
import pyarrow.compute as pc


def read_arrow(f):
    try:
        with pa.memory_map(f) as src:
            return pa.ipc.open_stream(src).read_all()
    except pa.ArrowInvalid:
        with pa.memory_map(f) as src:
            return pa.ipc.open_file(src).read_all()


def is1(col):
    return pc.equal(pc.cast(col, pa.string()), "1")


files = sorted(glob.glob(os.path.join(sys.argv[1], "artifacts", "**", "*.arrow"), recursive=True))
parts = [read_arrow(f).select(["file_sha", "dedup_primary", "has_scripts"]) for f in files]
t = pa.concat_tables(parts)
s = t.filter(is1(t["has_scripts"]))
print(f"has_scripts rows: {s.num_rows:,}")
print(f"  of which dedup_primary = 1: {pc.sum(is1(s['dedup_primary'])).as_py():,}")
print(f"  unique by file_sha: {pc.count_distinct(s['file_sha']).as_py():,}")
