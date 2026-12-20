"""Rule-based detectors: regex candidates confirmed by checksums or context.

This layer is offline, deterministic and fast. It runs before any LLM call,
so structured identifiers never leave the machine.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Iterable, Optional

from . import validators as v


@dataclass(frozen=True)
class Entity:
    type: str
    start: int
    end: int
    text: str
    source: str = "rules"


@dataclass(frozen=True)
class Rule:
    type: str
    pattern: re.Pattern
    priority: int
    validate: Optional[Callable[[str], bool]] = None
    # Regex that must match the text just before the candidate.
    context: Optional[re.Pattern] = None
    context_window: int = 40
    # If this matches right before the candidate, it outranks everything
    # (e.g. "A/c no 2202..." is an account even if it passes Verhoeff).
    strong_context: Optional[re.Pattern] = None


_NB = r"(?<![\w])"  # no word char before
_NA = r"(?![\w])"  # no word char after
# Digit groups: also refuse a neighbouring group, so "4425 0839 5399 9955"
# is never read as a 12-digit Aadhaar plus a stray "9955".
_DB = r"(?<![A-Za-z0-9_+])(?<!\d\d[ .\-\n])"
_DA = r"(?![A-Za-z0-9_])(?![ .\-\n]\d\d)"
_STRONG_PRIORITY = 1000

_ABHA_CONTEXT = re.compile(r"\babha\b|health\s*(?:id|account)|आभा|ఆభా", re.I)
_UAN_CONTEXT = re.compile(r"\buan\b|\bepfo?\b|\bpf\b|provident\s+fund|universal\s+account", re.I)

RULES: tuple[Rule, ...] = (
    Rule(
        "EMAIL",
        re.compile(_NB + r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}" + _NA),
        100,
    ),
    Rule(
        "GSTIN",
        re.compile(_NB + r"\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]" + _NA, re.I),
        95,
        v.is_gstin,
    ),
    Rule(
        "AADHAAR",
        re.compile(_DB + r"[2-9]\d{3}(?:[ .\-]|\r?\n)?\d{4}(?:[ .\-]|\r?\n)?\d{4}" + _DA),
        90,
        v.is_aadhaar,
    ),
    Rule(
        "DRIVING_LICENCE",
        re.compile(_NB + r"[A-Z]{2}[ -]?\d{2}[ -]?\d{4}[ -]?\d{7}" + _NA, re.I),
        87,
        v.is_driving_licence,
    ),
    Rule(
        "ABHA",
        # The printed card layout is distinctive enough on its own.
        re.compile(_DB + r"91-\d{4}-\d{4}-\d{4}" + _DA),
        88,
        v.is_abha_formatted,
    ),
    Rule(
        "ABHA",
        re.compile(_DB + r"\d{2}[ -]?\d{4}[ -]?\d{4}[ -]?\d{4}" + _DA),
        88,
        v.is_abha,
        context=_ABHA_CONTEXT,
        strong_context=re.compile("(?:" + _ABHA_CONTEXT.pattern + r")\s*(?:n[o0]|number|num|नंबर|నంబర్)?\W{0,5}$", re.I),
    ),
    Rule(
        "UAN",
        re.compile(_DB + r"\d{4}[ -]?\d{4}[ -]?\d{4}" + _DA),
        55,
        v.is_uan,
        context=_UAN_CONTEXT,
        strong_context=re.compile(
            r"(\buan|\bepfo?|\bpf|universal\s+account)\s*(n[o0]|number|num|नंबर|నంబర్)?\.?\s*[:#-]?\s*$", re.I
        ),
    ),
    Rule(
        "CARD",
        re.compile(_DB + r"\d(?:[ -]?\d){12,18}" + _DA),
        85,
        v.is_card,
    ),
    Rule(
        "PAN",
        re.compile(_NB + r"[A-Z]{3}[ABCFGHJLPT][A-Z] ?\d{4} ?[A-Z]" + _NA, re.I),
        80,
        v.is_pan,
    ),
    Rule(
        "IFSC",
        re.compile(_NB + r"[A-Z]{4}0[A-Z0-9]{6}" + _NA),
        75,
        v.is_ifsc,
    ),
    Rule(
        "UPI_ID",
        # handle@psp, where the PSP part has no dot (that would be an email).
        re.compile(r"(?<![\w.])[A-Za-z0-9][\w.\-]{1,255}@[A-Za-z][A-Za-z0-9]{1,63}(?![\w@])(?!\.\w)"),
        70,
    ),
    Rule(
        "PHONE",
        re.compile(r"(?<![A-Za-z0-9_+(])(?:\(?\+91\)?[ -]?|91[ -]|0)?[6-9]\d{4}[ -]?\d{5}(?![A-Za-z0-9_])"),
        60,
        v.is_indian_mobile,
    ),
    Rule(
        "VEHICLE_REG",
        re.compile(
            _NB + r"(?:[A-Z]{2}[ -]?\d{1,2}[ -]?[A-Z]{1,3}[ -]?\d{4}|\d{2}[ -]?BH[ -]?\d{4}[ -]?[A-Z]{1,2})" + _NA,
            re.I,
        ),
        50,
        v.is_vehicle_reg,
    ),
    Rule(
        "VOTER_ID",
        re.compile(_NB + r"[A-Z]{3}\d{7}" + _NA),
        45,
    ),
    Rule(
        "PASSPORT",
        re.compile(_NB + r"[A-PR-WY][1-9]\d ?\d{4}[1-9]" + _NA),
        40,
        context=re.compile(r"passp[o0]rt", re.I),
    ),
    Rule(
        "BANK_ACCOUNT",
        re.compile(_DB + r"\d(?: ?\d){8,17}" + _DA),
        35,
        context=re.compile(r"(a\s*/\s*c|\bacc\b|acc(?:oun)?t|acct|bank|खाता|ఖాతా)", re.I),
        strong_context=re.compile(
            r"((?<!universal\s)(a\s*/\s*c|\bacc|acc(?:oun)?t|acct)\.?\s*(n[o0]|number|num)?"
            r"|(खाता|ఖాతా)\s*(संख्या|नंबर|సంఖ్య|నంబర్)?)\.?\s*[:#-]?\s*$",
            re.I,
        ),
    ),
    Rule(
        "PIN_CODE",
        re.compile(r"(?<![A-Za-z0-9_])[1-9]\d{2} ?\d{3}(?![A-Za-z0-9_])"),
        30,
        context=re.compile(
            r"(pin\s*(?:code)?|pincode|postal\s*code|zip)\W{0,5}$|[A-Za-z]{3,}\s*[-,]\s*$"
            # native-script "PIN code" anywhere in the window (Hindi, Telugu, Tamil)
            r"|पिन\s*(?:कोड)?|పిన్\s*(?:కోడ్)?|பின்\s*கோடு|பின்கோடு",
            re.I,
        ),
        context_window=30,
    ),
)

ALL_TYPES: tuple[str, ...] = tuple(dict.fromkeys(r.type for r in RULES))


def _candidates(text: str, rules: Iterable[Rule]) -> list[tuple[int, Entity]]:
    found: list[tuple[int, Entity]] = []
    for rule in rules:
        for m in rule.pattern.finditer(text):
            value = m.group(0)
            if rule.validate and not rule.validate(value):
                continue
            before = text[max(0, m.start() - rule.context_window) : m.start()]
            if rule.context and not rule.context.search(before):
                continue
            priority = rule.priority
            if rule.strong_context and rule.strong_context.search(before):
                priority = _STRONG_PRIORITY
            found.append((priority, Entity(rule.type, m.start(), m.end(), value)))
    return found


def resolve_overlaps(cands: list[tuple[int, Entity]]) -> list[Entity]:
    """Keep the highest-priority (then longest) entity where spans overlap."""
    cands = sorted(cands, key=lambda c: (-c[0], -(c[1].end - c[1].start), c[1].start))
    kept: list[Entity] = []
    for _, ent in cands:
        if all(ent.end <= k.start or ent.start >= k.end for k in kept):
            kept.append(ent)
    return sorted(kept, key=lambda e: e.start)


def detect(text: str, types: Optional[Iterable[str]] = None) -> list[Entity]:
    """Find rule-based PII entities in ``text``."""
    wanted = set(types) if types is not None else None
    unknown = (wanted or set()) - set(ALL_TYPES)
    if unknown:
        raise ValueError(f"Unknown entity types: {sorted(unknown)}")
    rules = [r for r in RULES if wanted is None or r.type in wanted]
    return resolve_overlaps(_candidates(text, rules))
