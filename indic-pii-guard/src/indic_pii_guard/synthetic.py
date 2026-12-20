"""Generate fake but structurally valid Indian identifiers for tests and evals.

Every value here is random. Checksums pass so the detectors treat them as
real, but they are not tied to any person. Never put real IDs in tests.
"""

from __future__ import annotations

import random
import string

from .validators import VEHICLE_STATE_CODES, gstin_check_char, luhn_valid, verhoeff_check_digit

_U = string.ascii_uppercase


def aadhaar(rng: random.Random, sep: str = " ") -> str:
    body = str(rng.randint(2, 9)) + "".join(rng.choice(string.digits) for _ in range(10))
    d = body + verhoeff_check_digit(body)
    return sep.join((d[:4], d[4:8], d[8:])) if sep is not None else d


def invalid_aadhaar(rng: random.Random) -> str:
    """12 digits that fail the Verhoeff check (looks like an order number)."""
    while True:
        body = str(rng.randint(2, 9)) + "".join(rng.choice(string.digits) for _ in range(10))
        good = verhoeff_check_digit(body)
        bad = str((int(good) + rng.randint(1, 9)) % 10)
        return body + bad


def pan(rng: random.Random) -> str:
    return (
        "".join(rng.choice(_U) for _ in range(3))
        + rng.choice("PCHFT")
        + rng.choice(_U)
        + "".join(rng.choice(string.digits) for _ in range(4))
        + rng.choice(_U)
    )


def gstin(rng: random.Random) -> str:
    first14 = f"{rng.randint(1, 37):02d}" + pan(rng) + rng.choice("123456789") + "Z"
    return first14 + gstin_check_char(first14)


def phone(rng: random.Random) -> str:
    num = rng.choice("6789") + "".join(rng.choice(string.digits) for _ in range(9))
    style = rng.randint(0, 3)
    if style == 0:
        return num
    if style == 1:
        return f"+91 {num}"
    if style == 2:
        return f"+91-{num[:5]}-{num[5:]}"
    return f"{num[:5]} {num[5:]}"


def card(rng: random.Random) -> str:
    while True:
        d = rng.choice("45") + "".join(rng.choice(string.digits) for _ in range(15))
        if luhn_valid(d):
            return " ".join(d[i : i + 4] for i in range(0, 16, 4))


def ifsc(rng: random.Random) -> str:
    return "".join(rng.choice(_U) for _ in range(4)) + "0" + "".join(rng.choice(_U + string.digits) for _ in range(6))


def upi(rng: random.Random) -> str:
    user = rng.choice(["ravi", "priya.k", "anil_99", "sita.r", "kumar2024", "lakshmi"])
    return f"{user}{rng.randint(1, 999)}@{rng.choice(['okhdfcbank', 'okicici', 'ybl', 'paytm', 'oksbi', 'axl'])}"


def email(rng: random.Random) -> str:
    user = rng.choice(["ravi.kumar", "priya", "a.sharma", "venkat99"])
    return f"{user}{rng.randint(1, 99)}@{rng.choice(['example.com', 'mail.example.in', 'test.org'])}"


def vehicle(rng: random.Random) -> str:
    st = rng.choice(sorted(VEHICLE_STATE_CODES))
    return f"{st} {rng.randint(1, 99):02d} {''.join(rng.choice(_U) for _ in range(2))} {rng.randint(1, 9999):04d}"


def voter_id(rng: random.Random) -> str:
    return "".join(rng.choice(_U) for _ in range(3)) + "".join(rng.choice(string.digits) for _ in range(7))


def passport(rng: random.Random) -> str:
    return (
        rng.choice("ABCDEFGHJKLMNPRSTUVW")
        + str(rng.randint(1, 9))
        + "".join(rng.choice(string.digits) for _ in range(5))
        + str(rng.randint(1, 9))
    )


def bank_account(rng: random.Random) -> str:
    return str(rng.randint(1, 9)) + "".join(rng.choice(string.digits) for _ in range(rng.randint(10, 15)))


def pin_code(rng: random.Random) -> str:
    return str(rng.randint(1, 8)) + "".join(rng.choice(string.digits) for _ in range(5))


def abha(rng: random.Random) -> str:
    d = "91" + "".join(rng.choice(string.digits) for _ in range(12))
    return f"{d[:2]}-{d[2:6]}-{d[6:10]}-{d[10:]}"


def uan(rng: random.Random) -> str:
    return "10" + "".join(rng.choice(string.digits) for _ in range(10))


def driving_licence(rng: random.Random) -> str:
    st = rng.choice(sorted(VEHICLE_STATE_CODES))
    rto = f"{rng.randint(1, 99):02d}"
    year = str(rng.randint(1990, 2024))
    serial = f"{rng.randint(1, 9999999):07d}"
    style = rng.randint(0, 2)
    if style == 0:
        return st + rto + year + serial
    if style == 1:
        return f"{st}-{rto}{year}{serial}"
    return f"{st}{rto} {year}{serial}"
