"""Score the rule layer on the real-world style benchmark.

A gold entity counts as caught if a prediction of the same type overlaps it.
It counts as a *partial leak* if it was caught but some of its characters were
left unmasked. Every prediction that matches no gold entity is a false positive.

    python evals/realworld/score.py [--markdown] [--details]
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from indic_pii_guard import detect


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(Path(__file__).with_name("realworld.jsonl")))
    ap.add_argument("--markdown", action="store_true")
    ap.add_argument("--details", action="store_true", help="list every miss, leak and false positive")
    args = ap.parse_args()

    caught, missed, leaks, fps = Counter(), Counter(), Counter(), Counter()
    notes = []
    rows = [json.loads(line) for line in open(args.data, encoding="utf-8")]
    for row in rows:
        text, gold = row["text"], row["labels"]
        preds = detect(text)
        used = set()
        for g in gold:
            hits = [i for i, p in enumerate(preds) if p.type == g["type"] and p.start < g["end"] and p.end > g["start"]]
            if not hits:
                missed[g["type"]] += 1
                notes.append(f"MISS  {g['type']:<12} {text[g['start'] : g['end']]!r}")
                continue
            caught[g["type"]] += 1
            used.update(hits)
            covered = set()
            for i in hits:
                covered.update(range(preds[i].start, preds[i].end))
            if any(text[k].isalnum() and k not in covered for k in range(g["start"], g["end"])):
                leaks[g["type"]] += 1
                notes.append(f"LEAK  {g['type']:<12} {text[g['start'] : g['end']]!r}")
        for i, p in enumerate(preds):
            if i not in used:
                fps[p.type] += 1
                notes.append(f"FP    {p.type:<12} {p.text!r}")

    types = sorted(set(caught) | set(missed) | set(fps))
    tot_c, tot_m, tot_f, tot_l = (sum(x.values()) for x in (caught, missed, fps, leaks))

    def pct(a, b):
        return f"{a / b:.0%}" if b else "n/a"

    if args.markdown:
        print(f"Rule layer on {len(rows)} hand-written samples (overlap match):\n")
        print("| Entity | Gold | Caught | Missed | Partial leaks | False positives |")
        print("|---|---:|---:|---:|---:|---:|")
        for t in types:
            print(f"| {t} | {caught[t] + missed[t]} | {caught[t]} | {missed[t]} | {leaks[t]} | {fps[t]} |")
        print(f"| **Total** | {tot_c + tot_m} | {tot_c} | {tot_m} | {tot_l} | {tot_f} |")
        print(f"\nRecall {pct(tot_c, tot_c + tot_m)}, precision {pct(tot_c, tot_c + tot_f)}.")
    else:
        print(
            f"{len(rows)} samples: recall {pct(tot_c, tot_c + tot_m)}, precision {pct(tot_c, tot_c + tot_f)}, "
            f"partial leaks {tot_l}"
        )
    if args.details:
        print()
        print("\n".join(notes))


if __name__ == "__main__":
    main()
