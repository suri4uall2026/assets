"""Scan files for Indian PII: for pre-commit hooks and CI.

    indic-pii-guard check $(git ls-files)

Exits 1 if anything is found. Output never repeats a full value, only its type,
location and last few characters, so CI logs don't leak what they report.
Silence a line on purpose by adding ``pii-guard: ignore`` to it.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Optional

from . import rules

IGNORE_MARK = re.compile(r"pii-guard:\s*ignore", re.IGNORECASE)
# Emails are everywhere in code (authors, package metadata) and rarely a leak.
DEFAULT_CHECK_TYPES = tuple(t for t in rules.ALL_TYPES if t != "EMAIL")
MAX_FILE_BYTES = 2_000_000


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    column: int
    type: str
    hint: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}:{self.column}: {self.type} {self.hint}"


def _hint(value: str) -> str:
    """Last 4 meaningful characters only, e.g. '...6311'."""
    compact = re.sub(r"[\s-]", "", value)
    return "..." + compact[-4:] if len(compact) > 4 else "..."


def check_text(text: str, path: str = "<text>", types: Optional[Iterable[str]] = None) -> list[Finding]:
    wanted = tuple(types) if types is not None else DEFAULT_CHECK_TYPES
    findings: list[Finding] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        if IGNORE_MARK.search(line):
            continue
        for e in rules.detect(line, wanted):
            findings.append(Finding(path, lineno, e.start + 1, e.type, _hint(e.text)))
    return findings


def check_file(path: str, types: Optional[Iterable[str]] = None) -> list[Finding]:
    try:
        with open(path, "rb") as fh:
            data = fh.read(MAX_FILE_BYTES + 1)
    except (OSError, IsADirectoryError):
        return []
    if len(data) > MAX_FILE_BYTES or b"\0" in data:
        return []  # binary or very large: skip
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return []
    return check_text(text, path, types)


def run(paths: Sequence[str], types: Optional[Iterable[str]] = None, out=print) -> int:
    findings = [f for p in paths for f in check_file(p, types)]
    for f in findings:
        out(str(f))
    if findings:
        out(
            f"\nindic-pii-guard: found {len(findings)} possible PII value(s). Remove them, use synthetic "
            "values, or add 'pii-guard: ignore' to the line if it is intentional."
        )
        return 1
    return 0
