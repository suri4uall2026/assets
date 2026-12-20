"""Score the rule layer against evals/dataset.jsonl (exact span + type match).

python evals/score.py
python evals/score.py --markdown   # table for the README
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from indic_pii_guard import detect


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(Path(__file__).with_name("dataset.jsonl")))
    ap.add_argument("--markdown", action="store_true")
    args = ap.parse_args()

    tp, fp, fn = Counter(), Counter(), Counter()
    n = 0
    for line in open(args.data, encoding="utf-8"):
        row = json.loads(line)
        n += 1
        gold = {(lb["type"], lb["start"], lb["end"]) for lb in row["labels"]}
        pred = {(e.type, e.start, e.end) for e in detect(row["text"])}
        for t, *_ in gold & pred:
            tp[t] += 1
        for t, *_ in pred - gold:
            fp[t] += 1
        for t, *_ in gold - pred:
            fn[t] += 1

    types = sorted(set(tp) | set(fp) | set(fn))

    def prf(t=None):
        a = sum(tp.values()) if t is None else tp[t]
        b = sum(fp.values()) if t is None else fp[t]
        c = sum(fn.values()) if t is None else fn[t]
        p = a / (a + b) if a + b else 1.0
        r = a / (a + c) if a + c else 1.0
        f = 2 * p * r / (p + r) if p + r else 0.0
        return a + c, p, r, f

    if args.markdown:
        print(f"Rule layer on {n} synthetic samples (exact span and type match):\n")
        print("| Entity | Support | Precision | Recall | F1 |")
        print("|---|---:|---:|---:|---:|")
        for t in types:
            sup, p, r, f = prf(t)
            print(f"| {t} | {sup} | {p:.3f} | {r:.3f} | {f:.3f} |")
        sup, p, r, f = prf()
        print(f"| **Overall** | {sup} | {p:.3f} | {r:.3f} | {f:.3f} |")
    else:
        print(f"{n} samples")
        for t in types + [None]:
            sup, p, r, f = prf(t)
            print(f"{(t or 'OVERALL'):14} support={sup:5d}  P={p:.3f}  R={r:.3f}  F1={f:.3f}")


if __name__ == "__main__":
    main()
