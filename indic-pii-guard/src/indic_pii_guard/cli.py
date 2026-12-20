"""Command line: indic-pii-guard scan|mask [FILE]  (reads stdin if no file)."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .guard import PIIGuard
from .rules import ALL_TYPES


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="indic-pii-guard",
        description="Find and mask Indian PII (Aadhaar, PAN, GSTIN, UPI, phone, ...) in text.",
    )
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("command", choices=["scan", "mask"], help="scan: entities as JSON; mask: masked text")
    parser.add_argument("file", nargs="?", help="input file (default: stdin)")
    parser.add_argument("--types", help=f"comma-separated subset of: {','.join(ALL_TYPES)}")
    parser.add_argument("--redact", action="store_true", help="use [TYPE] instead of reversible <TYPE_n> placeholders")
    args = parser.parse_args(argv)

    text = open(args.file, encoding="utf-8").read() if args.file else sys.stdin.read()
    types = [t.strip().upper() for t in args.types.split(",")] if args.types else None
    guard = PIIGuard(types=types, mode="redact" if args.redact else "placeholder")

    if args.command == "scan":
        out = [{"type": e.type, "start": e.start, "end": e.end, "text": e.text} for e in guard.detect(text)]
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        sys.stdout.write(guard.mask(text).text)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
