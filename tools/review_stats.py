"""Recompute the RQ3 review statistics reported in the paper.

Usage (from the package root):
    python tools/review_stats.py

Reads rq3_review/ and prints:
  - scanner label distribution over the 142,885 skills
  - final verdict counts for the 6,360 skills labelled MALICIOUS
  - reviewer agreement and Cohen's kappa (six verdicts; malicious vs other)
    with 95% bootstrap confidence intervals (5,000 resamples, seed 1)
  - binary disagreements and the two type-only malicious disagreements
  - outcome of the 100 random severity adjudications
"""
import ast
import csv
import glob
import os
import random
import re
from collections import Counter

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "rq3_review")
MAL = {"in the wild", "research benchmark", "test fixture"}


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    return po, (po - pe) / (1 - pe)


def bootstrap(a, b, reps=5000, seed=1):
    rng = random.Random(seed)
    n = len(a)
    ks = []
    for _ in range(reps):
        idx = [rng.randrange(n) for _ in range(n)]
        ks.append(kappa([a[i] for i in idx], [b[i] for i in idx])[1])
    ks.sort()
    return ks[int(0.025 * reps)], ks[int(0.975 * reps) - 1]


def main():
    labels = Counter()
    for f in sorted(glob.glob(os.path.join(ROOT, "batch*", "*.txt"))):
        m = re.search(r"label counts: (\{.*\})", open(f, encoding="utf-8").read())
        if m:
            labels.update(ast.literal_eval(m.group(1)))
    total = sum(labels.values())
    print(f"Scanner labels ({total:,} skills):")
    for k, v in labels.most_common():
        print(f"  {k:10s} {v:6,}  {100 * v / total:.1f}%")

    fv = list(csv.DictReader(open(os.path.join(ROOT, "adjudication", "final_verdicts.csv"), encoding="utf-8")))
    print(f"\nFinal verdicts ({len(fv):,} skills):")
    for k, v in Counter(r["final_verdict"] for r in fv).most_common():
        print(f"  {k:20s} {v:5,}")
    print("  confirmed malicious ", sum(r["final_verdict"] in MAL for r in fv))
    print("Basis:", dict(Counter(r["basis"] for r in fv)))

    r1 = [r["reviewer1"] for r in fv]
    r2 = [r["reviewer2"] for r in fv]
    b1 = ["m" if v in MAL else "o" for v in r1]
    b2 = ["m" if v in MAL else "o" for v in r2]
    po, k6 = kappa(r1, r2)
    lo, hi = bootstrap(r1, r2)
    print(f"\nSix verdicts: agree {sum(x == y for x, y in zip(r1, r2)):,} ({100 * po:.1f}%), kappa {k6:.3f} [{lo:.3f}, {hi:.3f}]")
    po, kb = kappa(b1, b2)
    lo, hi = bootstrap(b1, b2)
    print(f"Malicious vs other: agree {sum(x == y for x, y in zip(b1, b2)):,} ({100 * po:.1f}%), kappa {kb:.3f} [{lo:.3f}, {hi:.3f}]")
    print("Binary disagreements:", sum(x != y for x, y in zip(b1, b2)))
    print("Both malicious, different type:",
          sum(x != y and x in MAL and y in MAL for x, y in zip(r1, r2)))

    by_id = {r["package_id"]: r for r in fv}
    sheet = list(csv.reader(open(os.path.join(ROOT, "adjudication", "adjudication_100_blind_completed.csv"), encoding="utf-8")))
    side = Counter()
    for row in sheet[1:]:
        if not row or not row[0]:
            continue
        r = by_id[row[2]]
        f = r["final_verdict"]
        side["Reviewer 1" if f == r["reviewer1"] else "Reviewer 2" if f == r["reviewer2"] else "neither"] += 1
    print("\n100 random severity adjudications:", dict(side))


if __name__ == "__main__":
    main()
