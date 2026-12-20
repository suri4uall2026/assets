"""Checksum and format validators for Indian identifiers.

Every validator takes the raw matched string (separators allowed) and returns
True only when the value is structurally valid. Checksums keep false positives
low: a random 12-digit order number will fail the Aadhaar Verhoeff check
about 90% of the time.
"""

from __future__ import annotations

import re
from datetime import date

# ---------------------------------------------------------------------------
# Verhoeff (Aadhaar)
# ---------------------------------------------------------------------------

_VERHOEFF_D = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 2, 3, 4, 0, 6, 7, 8, 9, 5),
    (2, 3, 4, 0, 1, 7, 8, 9, 5, 6),
    (3, 4, 0, 1, 2, 8, 9, 5, 6, 7),
    (4, 0, 1, 2, 3, 9, 5, 6, 7, 8),
    (5, 9, 8, 7, 6, 0, 4, 3, 2, 1),
    (6, 5, 9, 8, 7, 1, 0, 4, 3, 2),
    (7, 6, 5, 9, 8, 2, 1, 0, 4, 3),
    (8, 7, 6, 5, 9, 3, 2, 1, 0, 4),
    (9, 8, 7, 6, 5, 4, 3, 2, 1, 0),
)
_VERHOEFF_P = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 5, 7, 6, 2, 8, 3, 0, 9, 4),
    (5, 8, 0, 3, 7, 9, 6, 1, 4, 2),
    (8, 9, 1, 6, 0, 4, 3, 5, 2, 7),
    (9, 4, 5, 3, 1, 2, 6, 8, 7, 0),
    (4, 2, 8, 6, 5, 7, 3, 9, 0, 1),
    (2, 7, 9, 3, 8, 0, 6, 4, 1, 5),
    (7, 0, 4, 6, 9, 1, 3, 2, 5, 8),
)
_VERHOEFF_INV = (0, 4, 3, 2, 1, 5, 6, 7, 8, 9)


def _digits(value: str) -> str:
    return re.sub(r"\D", "", value)


def verhoeff_valid(number: str) -> bool:
    """Return True if the digit string passes the Verhoeff checksum."""
    c = 0
    for i, ch in enumerate(reversed(number)):
        c = _VERHOEFF_D[c][_VERHOEFF_P[i % 8][int(ch)]]
    return c == 0


def verhoeff_check_digit(number: str) -> str:
    """Compute the Verhoeff check digit to append to ``number``."""
    c = 0
    for i, ch in enumerate(reversed(number)):
        c = _VERHOEFF_D[c][_VERHOEFF_P[(i + 1) % 8][int(ch)]]
    return str(_VERHOEFF_INV[c])


def is_aadhaar(value: str) -> bool:
    """12 digits, first digit 2-9, Verhoeff checksum valid."""
    d = _digits(value)
    return len(d) == 12 and d[0] in "23456789" and verhoeff_valid(d)


# ---------------------------------------------------------------------------
# PAN
# ---------------------------------------------------------------------------

# 4th character encodes the holder type (P=person, C=company, H=HUF, ...).
_PAN_RE = re.compile(r"^[A-Z]{3}[ABCFGHJLPT][A-Z][0-9]{4}[A-Z]$")


def is_pan(value: str) -> bool:
    return bool(_PAN_RE.match(value.upper().replace(" ", "")))


# ---------------------------------------------------------------------------
# GSTIN
# ---------------------------------------------------------------------------

_B36 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
_GSTIN_RE = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")


def gstin_check_char(first14: str) -> str:
    total = 0
    for i, ch in enumerate(first14.upper()):
        prod = _B36.index(ch) * (1 if i % 2 == 0 else 2)
        total += prod // 36 + prod % 36
    return _B36[(36 - total % 36) % 36]


def is_gstin(value: str) -> bool:
    v = value.upper()
    if not _GSTIN_RE.match(v):
        return False
    state = int(v[:2])
    if not (1 <= state <= 38 or state == 97 or state == 99):
        return False
    return gstin_check_char(v[:14]) == v[14]


# ---------------------------------------------------------------------------
# Payment cards (Luhn)
# ---------------------------------------------------------------------------


def luhn_valid(number: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed(number)):
        n = int(ch)
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def is_card(value: str) -> bool:
    d = _digits(value)
    return 13 <= len(d) <= 19 and d[0] in "23456" and luhn_valid(d)


# ---------------------------------------------------------------------------
# Simple format checks
# ---------------------------------------------------------------------------

_IFSC_RE = re.compile(r"^[A-Z]{4}0[A-Z0-9]{6}$")


def is_ifsc(value: str) -> bool:
    return bool(_IFSC_RE.match(value.upper()))


def is_indian_mobile(value: str) -> bool:
    d = _digits(value)
    if len(d) == 12 and d.startswith("91"):
        d = d[2:]
    elif len(d) == 11 and d.startswith("0"):
        d = d[1:]
    return len(d) == 10 and d[0] in "6789"


# Registration state/UT codes used on Indian number plates.
VEHICLE_STATE_CODES = frozenset(
    "AN AP AR AS BR CG CH DD DL DN GA GJ HP HR JH JK KA KL LA LD MH ML MN MP "
    "MZ NL OD OR PB PY RJ SK TN TR TS UK UP WB".split()
)


def is_vehicle_reg(value: str) -> bool:
    v = re.sub(r"[\s-]", "", value.upper())
    if re.match(r"^\d{2}BH\d{4}[A-Z]{1,2}$", v):  # Bharat (BH) series
        return True
    m = re.match(r"^([A-Z]{2})(\d{1,2})([A-Z]{1,3})(\d{4})$", v)
    return bool(m) and m.group(1) in VEHICLE_STATE_CODES and m.group(4) != "0000"


# ---------------------------------------------------------------------------
# ABHA, UAN, driving licence
# ---------------------------------------------------------------------------


def is_abha(value: str) -> bool:
    """ABHA (Ayushman Bharat Health Account) number: 14 digits.

    No checksum is publicly documented, so rules pair this with a context word
    or the distinctive ``91-XXXX-XXXX-XXXX`` layout.
    """
    return len(_digits(value)) == 14


_ABHA_FORMATTED_RE = re.compile(r"^91-\d{4}-\d{4}-\d{4}$")


def is_abha_formatted(value: str) -> bool:
    """The hyphenated ``91-XXXX-XXXX-XXXX`` layout printed on ABHA cards."""
    return bool(_ABHA_FORMATTED_RE.match(value))


def is_uan(value: str) -> bool:
    """EPFO Universal Account Number: 12 digits (no public checksum)."""
    return len(_digits(value)) == 12


def is_driving_licence(value: str) -> bool:
    """State code + 2-digit RTO + issue year + 7-digit serial (15 characters).

    The state code must be a known one and the year plausible (1950 to this year).
    """
    v = re.sub(r"[\s-]", "", value.upper())
    m = re.match(r"^([A-Z]{2})(\d{2})(\d{4})(\d{7})$", v)
    if not m or m.group(1) not in VEHICLE_STATE_CODES:
        return False
    return 1950 <= int(m.group(3)) <= date.today().year and m.group(4) != "0000000"
