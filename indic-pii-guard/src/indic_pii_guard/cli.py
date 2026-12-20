"""Command line: indic-pii-guard scan|mask [FILE] (stdin if no file), or indic-pii-guard serve."""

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
    parser.add_argument(
        "command",
        choices=["scan", "mask", "serve"],
        help="scan: entities as JSON; mask: masked text; serve: run the masking proxy",
    )
    parser.add_argument("file", nargs="?", help="input file (default: stdin)")
    parser.add_argument("--types", help=f"comma-separated subset of: {','.join(ALL_TYPES)}")
    parser.add_argument("--redact", action="store_true", help="use [TYPE] instead of reversible <TYPE_n> placeholders")
    proxy = parser.add_argument_group("serve options")
    proxy.add_argument("--host", default="127.0.0.1", help="proxy host (default: 127.0.0.1)")
    proxy.add_argument("--port", type=int, default=8787, help="proxy port (default: 8787)")
    proxy.add_argument("--upstream", help="upstream API base URL (default: OpenAI)")
    args = parser.parse_args(argv)

    if args.command == "serve":  # pragma: no cover
        from .proxy import serve

        serve(host=args.host, port=args.port, upstream=args.upstream)
        return 0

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
