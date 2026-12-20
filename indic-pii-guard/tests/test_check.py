import random

from indic_pii_guard import synthetic as s
from indic_pii_guard.check import check_file, check_text
from indic_pii_guard.cli import main

RNG = random.Random(21)


def test_finds_and_reports_without_leaking():
    a = s.aadhaar(RNG)
    findings = check_text(f"ok line\nuser aadhaar = '{a}'\n", path="cfg.py")
    assert len(findings) == 1
    f = findings[0]
    assert (f.path, f.line, f.type) == ("cfg.py", 2, "AADHAAR")
    assert a not in str(f) and a.replace(" ", "")[-4:] in str(f)


def test_ignore_marker_and_emails_skipped_by_default():
    p = s.pan(RNG)
    text = f"PAN {p}  # pii-guard: ignore\nauthor = 'dev@example.com'\n"
    assert check_text(text) == []
    assert [f.type for f in check_text("x dev@example.com", types=["EMAIL"])] == ["EMAIL"]


def test_skips_binary_and_missing(tmp_path):
    b = tmp_path / "img.bin"
    b.write_bytes(b"\x00\x01PAN ABCPE1234F")
    assert check_file(str(b)) == []
    assert check_file(str(tmp_path / "missing.txt")) == []


def test_cli_exit_codes(tmp_path, capsys):
    clean = tmp_path / "clean.txt"
    clean.write_text("nothing to see\n", encoding="utf-8")
    dirty = tmp_path / "dirty.txt"
    dirty.write_text(f"call {s.phone(RNG)}\n", encoding="utf-8")

    assert main(["check", str(clean)]) == 0
    assert main(["check", str(clean), str(dirty)]) == 1
    out = capsys.readouterr().out
    assert "dirty.txt:1:6: PHONE" in out and "found 1 possible PII" in out
    assert main(["check", "--types", "PAN", str(dirty)]) == 0
