import random

import pytest

from indic_pii_guard import synthetic as s
from indic_pii_guard import validators as v

RNG = random.Random(42)


@pytest.mark.parametrize("_", range(50))
def test_generated_aadhaar_is_valid(_):
    assert v.is_aadhaar(s.aadhaar(RNG))


@pytest.mark.parametrize("_", range(50))
def test_wrong_check_digit_fails(_):
    assert not v.is_aadhaar(s.invalid_aadhaar(RNG))


def test_aadhaar_cannot_start_with_0_or_1():
    body = "12345678901"
    assert not v.is_aadhaar(body + v.verhoeff_check_digit(body))


def test_verhoeff_known_vector():
    # Classic Verhoeff example: 236 -> check digit 3.
    assert v.verhoeff_check_digit("236") == "3"
    assert v.verhoeff_valid("2363")


@pytest.mark.parametrize("_", range(50))
def test_generated_gstin_is_valid(_):
    assert v.is_gstin(s.gstin(RNG))


def test_gstin_bad_checksum():
    g = s.gstin(RNG)
    bad = g[:-1] + ("A" if g[-1] != "A" else "B")
    assert not v.is_gstin(bad)


def test_gstin_bad_state_code():
    first14 = "45" + s.pan(RNG) + "1Z"
    assert not v.is_gstin(first14 + v.gstin_check_char(first14))


@pytest.mark.parametrize(
    "value,ok", [("ABCPE1234F", True), ("abcpe1234f", True), ("ABCXE1234F", False), ("ABC1234567", False)]
)
def test_pan(value, ok):
    assert v.is_pan(value) is ok


@pytest.mark.parametrize(
    "value,ok",
    [("9876543210", True), ("+91 98765 43210", True), ("09876543210", True), ("5876543210", False), ("98765", False)],
)
def test_mobile(value, ok):
    assert v.is_indian_mobile(value) is ok


def test_luhn_card():
    assert v.is_card("4111 1111 1111 1111")
    assert not v.is_card("4111 1111 1111 1112")


@pytest.mark.parametrize(
    "value,ok", [("TS 09 EA 1234", True), ("MH12AB1234", True), ("22 BH 1234 AA", True), ("XX 09 EA 1234", False)]
)
def test_vehicle(value, ok):
    assert v.is_vehicle_reg(value) is ok
