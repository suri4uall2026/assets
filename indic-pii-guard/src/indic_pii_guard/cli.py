"""Command line.

indic-pii-guard scan|mask [FILE]      read FILE (or stdin), print entities or masked text
indic-pii-guard check FILE...         exit 1 if any file contains PII (pre-commit / CI)
indic-pii-guard serve                 run the masking proxy
"""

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
        choices=["scan", "mask", "check", "serve"],
        help="scan: entities as JSON; mask: masked text; check: fail if files contain PII; serve: run the proxy",
    )
    parser.add_argument("files", nargs="*", help="input file(s); scan/mask read stdin if none")
    parser.add_argument("--types", help=f"comma-separated subset of: {','.join(ALL_TYPES)}")
    parser.add_argument("--redact", action="store_true", help="use [TYPE] instead of reversible <TYPE_n> placeholders")
    proxy = parser.add_argument_group("serve options")
    proxy.add_argument("--host", default="127.0.0.1", help="proxy host (default: 127.0.0.1)")
    proxy.add_argument("--port", type=int, default=8787, help="proxy port (default: 8787)")
    proxy.add_argument("--upstream", help="upstream API base URL (default: OpenAI)")
    args = parser.parse_intermixed_args(argv)

    types = [t.strip().upper() for t in args.types.split(",")] if args.types else None

    if args.command == "serve":  # pragma: no cover
        from .proxy import serve

        serve(host=args.host, port=args.port, upstream=args.upstream)
        return 0

    if args.command == "check":
        from .check import run

        if types:
            PIIGuard(types=types)  # validate names
        return run(args.files, types)

    if len(args.files) > 1:
        parser.error(f"{args.command} takes at most one file")
    text = open(args.files[0], encoding="utf-8").read() if args.files else sys.stdin.read()
    guard = PIIGuard(types=types, mode="redact" if args.redact else "placeholder")

    if args.command == "scan":
        out = [{"type": e.type, "start": e.start, "end": e.end, "text": e.text} for e in guard.detect(text)]
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        sys.stdout.write(guard.mask(text).text)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
