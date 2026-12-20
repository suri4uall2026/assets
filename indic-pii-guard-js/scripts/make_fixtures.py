"""Regenerate the JS and PHP parity fixtures from the Python package.

    python indic-pii-guard-js/scripts/make_fixtures.py

Inputs: the Python eval set (indic-pii-guard/evals/dataset.jsonl) and
hand-picked edge cases (test/fixtures/edge_cases.jsonl). Outputs the
entities and masked text that the Python package produces for each text,
which the JS (test/parity.test.ts) and PHP (tests/ParityTest.php) ports
are checked against.
"""

from __future__ import annotations

import json
from pathlib import Path

from indic_pii_guard import PIIGuard, detect

ROOT = Path(__file__).resolve().parents[2]
FIX = ROOT / "indic-pii-guard-js" / "test" / "fixtures"
PHP_FIX = ROOT / "indic-pii-guard-php" / "tests" / "fixtures"


def texts() -> list[str]:
    out: list[str] = []
    for path in (ROOT / "indic-pii-guard" / "evals" / "dataset.jsonl", FIX / "edge_cases.jsonl"):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                out.append(json.loads(line)["text"])
    return out


def main() -> None:
    guard = PIIGuard()
    with (FIX / "parity.jsonl").open("w", encoding="utf-8") as p, (FIX / "mask.jsonl").open("w", encoding="utf-8") as m:
        for text in texts():
            ents = [[e.type, e.start, e.end] for e in detect(text)]
            p.write(json.dumps({"text": text, "entities": ents}, ensure_ascii=False) + "\n")
            m.write(json.dumps({"text": text, "masked": guard.mask(text).text}, ensure_ascii=False) + "\n")
    PHP_FIX.mkdir(parents=True, exist_ok=True)
    for name in ("parity.jsonl", "mask.jsonl"):
        (PHP_FIX / name).write_bytes((FIX / name).read_bytes())
    print(f"wrote fixtures for {len(texts())} texts")


if __name__ == "__main__":
    main()
