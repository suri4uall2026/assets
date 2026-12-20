import json
import random
from types import SimpleNamespace

import pytest

from indic_pii_guard import PIIGuard, Vault, detect, guarded_chat
from indic_pii_guard import synthetic as s
from indic_pii_guard.cli import main
from indic_pii_guard.llm import LLMDetector

RNG = random.Random(7)


def types_in(text):
    return [e.type for e in detect(text)]


# -- rule detection ---------------------------------------------------------


def test_detects_each_type():
    cases = {
        "AADHAAR": f"aadhaar {s.aadhaar(RNG)} ok",
        "PAN": f"PAN: {s.pan(RNG)}",
        "GSTIN": f"GST {s.gstin(RNG)}",
        "PHONE": f"call {s.phone(RNG)}",
        "EMAIL": f"mail {s.email(RNG)}",
        "UPI_ID": f"pay {s.upi(RNG)} now",
        "CARD": f"card {s.card(RNG)}",
        "IFSC": f"IFSC {s.ifsc(RNG)}",
        "VEHICLE_REG": f"car {s.vehicle(RNG)}",
        "VOTER_ID": f"EPIC {s.voter_id(RNG)}",
        "PASSPORT": f"passport no {s.passport(RNG)}",
        "BANK_ACCOUNT": f"A/c number 0{s.bank_account(RNG)}",
        "PIN_CODE": "Kukatpally, Hyderabad - 500072",
        "ABHA": f"ABHA {s.abha(RNG)}",
        "UAN": f"UAN: {s.uan(RNG)}",
        "DRIVING_LICENCE": f"DL no {s.driving_licence(RNG)}",
    }
    for expected, text in cases.items():
        assert types_in(text) == [expected], (expected, text)


def test_gstin_wins_over_embedded_pan():
    assert types_in(f"GSTIN {s.gstin(RNG)}") == ["GSTIN"]


def test_email_is_not_upi():
    assert types_in("write to ravi@example.com.") == ["EMAIL"]


def test_upi_at_sentence_end():
    assert types_in("send it to ravi@okhdfcbank.") == ["UPI_ID"]


@pytest.mark.parametrize(
    "text",
    [
        "Order 1234 5678 9012 is out for delivery",  # Verhoeff fails
        "Invoice number 500072 dated today",  # no PIN context
        "The year 2024 had 365 days",
        "Ticket 5876543210 closed",  # 10 digits, but mobiles start with 6-9
        "Model XX 09 EA 1234 is not a plate",  # XX is not a state code
        "Account manager will call",  # context word, no number
    ],
)
def test_negatives(text):
    assert detect(text) == []


def test_aadhaar_digits_inside_longer_number_ignored():
    a = s.aadhaar(RNG, sep="")
    assert types_in(f"ref 9{a}9") != ["AADHAAR"]


def test_card_not_split_into_aadhaar():
    for _ in range(30):
        c = s.card(RNG)
        assert types_in(f"card {c} block it") == ["CARD"], c


def test_account_context_beats_checksums():
    a = s.aadhaar(RNG, sep="")  # passes Verhoeff, but it is labelled as an account
    assert types_in(f"A/c no {a}, IFSC {s.ifsc(RNG)}") == ["BANK_ACCOUNT", "IFSC"]
    assert types_in(f"Account number: {a}") == ["BANK_ACCOUNT"]


@pytest.mark.parametrize(
    "fmt,expected",
    [
        (lambda a: f"{a[:4]}.{a[4:8]}.{a[8:]}", "AADHAAR"),  # dotted
        (lambda a: f"Aadhaar No: {a[:4]} {a[4:8]}\n{a[8:]}", "AADHAAR"),  # OCR line break
    ],
)
def test_aadhaar_messy_separators(fmt, expected):
    a = s.aadhaar(RNG, sep="")
    assert types_in(fmt(a)) == [expected]


def test_ocr_spaced_pan_and_bracketed_phone_and_lowercase_plate():
    p = s.pan(RNG)
    assert types_in(f"PAN {p[:5]} {p[5:9]} {p[9]}") == ["PAN"]
    found = detect("Mobile: (+91) 98765 43210")
    assert [(e.type, e.text) for e in found] == [("PHONE", "(+91) 98765 43210")]
    assert types_in("gaadi no ts09ea1234 ka challan") == ["VEHICLE_REG"]
    assert types_in("upgrade in 12 ab 1234 steps") == []  # 'IN' is not a state code


def test_spaced_account_number_needs_context():
    assert types_in("acc no. 8941 5595 2852 wrong") == ["BANK_ACCOUNT"]
    assert types_in("room 8941 5595 2852 booked") == []


def test_type_filter():
    text = f"PAN {s.pan(RNG)} phone {s.phone(RNG)}"
    assert [e.type for e in PIIGuard(types=["PAN"]).detect(text)] == ["PAN"]
    with pytest.raises(ValueError):
        PIIGuard(types=["NOPE"])


# -- masking ----------------------------------------------------------------


def test_round_trip():
    text = f"Aadhaar {s.aadhaar(RNG)}, PAN {s.pan(RNG)}, phone {s.phone(RNG)}"
    g = PIIGuard()
    m = g.mask(text)
    assert "<AADHAAR_1>" in m.text and "<PAN_1>" in m.text and "<PHONE_1>" in m.text
    assert g.unmask(m.text, m.vault) == text


def test_same_value_same_placeholder_across_formats():
    num = "9876543210"
    g = PIIGuard()
    vault = Vault()
    a = g.mask(f"call {num}", vault=vault).text
    b = g.mask("or +91 98765 43210", vault=vault).text
    assert a == "call <PHONE_1>" and b == "or <PHONE_1>"


def test_unmask_tolerates_spacing():
    g = PIIGuard()
    m = g.mask(f"PAN {s.pan(RNG)}")
    original = m.vault.original("<PAN_1>")
    assert g.unmask("Your PAN is < PAN_1 >", m.vault) == f"Your PAN is {original}"


def test_unknown_placeholder_left_alone():
    assert PIIGuard.unmask("hello <PAN_9>", Vault()) == "hello <PAN_9>"


def test_redact_mode():
    m = PIIGuard(mode="redact").mask(f"PAN {s.pan(RNG)}")
    assert m.text == "PAN [PAN]"


# -- LLM layer (fake client, no network) ------------------------------------


class FakeClient:
    """Mimics openai.OpenAI().chat.completions.create."""

    def __init__(self, reply):
        self.reply = reply
        self.calls = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        content = self.reply(kwargs) if callable(self.reply) else self.reply
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])


def test_llm_layer_masks_names_and_never_sees_aadhaar():
    a = s.aadhaar(RNG)
    reply = json.dumps(
        {
            "entities": [
                {"text": "Ravi Kumar", "type": "PERSON"},
                {"text": "Plot 12, Kukatpally", "type": "ADDRESS"},
                {"text": "not in text", "type": "PERSON"},  # hallucination: dropped
                {"text": "x", "type": "SALARY"},  # unknown type: dropped
            ]
        }
    )
    client = FakeClient(reply)
    g = PIIGuard(llm=LLMDetector(client=client, model="test-model"))
    text = f"Ravi Kumar lives at Plot 12, Kukatpally. Aadhaar {a}. Ravi Kumar paid."
    m = g.mask(text)

    sent = client.calls[0]["messages"][1]["content"]
    assert a not in sent and "<AADHAAR_1>" in sent
    assert m.text == "<PERSON_1> lives at <ADDRESS_1>. Aadhaar <AADHAAR_1>. <PERSON_1> paid."
    assert g.unmask(m.text, m.vault) == text


def test_llm_bad_json_is_ignored():
    g = PIIGuard(llm=LLMDetector(client=FakeClient("not json"), model="m"))
    assert g.mask("Ravi").text == "Ravi"


def test_llm_requires_model(monkeypatch):
    monkeypatch.delenv("INDIC_PII_GUARD_MODEL", raising=False)
    with pytest.raises(ValueError):
        LLMDetector(client=FakeClient("{}"))


# -- guarded_chat -------------------------------------------------------------


def test_guarded_chat_round_trip():
    p = s.pan(RNG)

    def echo(kwargs):
        user = kwargs["messages"][-1]["content"]
        assert p not in user
        return f"Noted, your PAN is {user.split()[-1]}"

    client = FakeClient(echo)
    reply, vault, raw = guarded_chat(
        client,
        PIIGuard(),
        [{"role": "system", "content": "Be brief."}, {"role": "user", "content": f"my PAN {p}"}],
        model="m",
    )
    assert reply == f"Noted, your PAN is {p}"
    assert "<PAN_1>" in raw.choices[0].message.content  # raw stays safe to log


# -- CLI ----------------------------------------------------------------------


def test_cli_scan_and_mask(tmp_path, capsys):
    f = tmp_path / "in.txt"
    f.write_text(f"PAN {s.pan(RNG)}", encoding="utf-8")
    main(["scan", str(f)])
    assert json.loads(capsys.readouterr().out)[0]["type"] == "PAN"
    main(["mask", str(f)])
    assert capsys.readouterr().out == "PAN <PAN_1>"


# -- issue #12: Indic-script neighbours, Tamil PIN context, noisy OCR labels --


@pytest.mark.parametrize("seed", range(10))
def test_phone_glued_to_indic_script(seed):
    rng = random.Random(seed)
    p = s.phone(rng)
    text = f"[7:04 pm] అక్క: {p}కి కాల్ చేయి"
    found = detect(text)
    assert [(e.type, e.text) for e in found] == [("PHONE", p)]
    assert [e.type for e in detect(f"फोन{p} पर कॉल करो")] == ["PHONE"]


def test_digits_glued_to_latin_letters_still_rejected():
    assert detect("ID9876543210 is a reference") == []
    assert detect("ref 9876543210abc") == []


def test_pin_code_with_native_script_context():
    text = "10:12 A: பின் கோடு?\n10:13 B: 500081 தான்.. delivery உண்டா?"
    assert [(e.type, e.text) for e in detect(text)] == [("PIN_CODE", "500081")]
    assert types_in("पिन कोड 500081 है") == ["PIN_CODE"]
    assert types_in("పిన్ కోడ్: 500081") == ["PIN_CODE"]
    assert detect("பின் 500081 வந்தது") == []  # "பின்" alone also means "after"


@pytest.mark.parametrize("seed", range(20))
def test_noisy_ocr_account_label(seed):
    rng = random.Random(seed)
    b, i = s.bank_account(rng), s.ifsc(rng)
    text = f"REFUND RE0UEST\nA / C  N0\n{b}\t| I F S C\n{i}\n--- fold here ---"
    assert [(e.type, e.text) for e in detect(text)] == [("BANK_ACCOUNT", b), ("IFSC", i)]


def test_noisy_ocr_passport_label():
    rng = random.Random(3)
    v, p = s.voter_id(rng), s.passport(rng)
    text = f"[scan 02] पता प्रमाण / ID PR00F\nEPIC | {v}\nPassp0rt No.:{p} | exp: __/__/____"
    assert [(e.type, e.text) for e in detect(text)] == [("VOTER_ID", v), ("PASSPORT", p)]


# -- ABHA, UAN, driving licence (#1, #2, #3) --------------------------------


def test_abha_card_layout_needs_no_context():
    a = s.abha(RNG)
    assert [(e.type, e.text) for e in detect(f"id {a} attached")] == [("ABHA", a)]


@pytest.mark.parametrize("ctx", ["ABHA number:", "Health ID", "आभा नंबर", "ఆభా నంబర్"])
def test_abha_other_layouts_need_context(ctx):
    digits = s.abha(RNG).replace("-", "")
    spaced = f"{digits[:2]} {digits[2:6]} {digits[6:10]} {digits[10:]}"
    assert types_in(f"{ctx} {spaced}") == ["ABHA"]
    assert types_in(f"ref {spaced}") == []


def test_uan_context_beats_aadhaar_checksum():
    a = s.aadhaar(RNG)  # Verhoeff-valid, would be AADHAAR on its own
    assert types_in(f"aadhaar {a}") == ["AADHAAR"]
    assert types_in(f"UAN: {a}") == ["UAN"]
    assert types_in(f"PF number {a}") == ["UAN"]
    assert types_in(f"Universal Account Number: {a}") == ["UAN"]


def test_uan_needs_context():
    assert types_in(f"order {s.uan(RNG)} shipped") == []


@pytest.mark.parametrize(
    "value",
    ["MH1420110062821", "MH-1420110062821", "MH14 20110062821", "TS09-2015-0012345", "ka 05 2019 1234567"],
)
def test_driving_licence_layouts(value):
    assert [(e.type, e.text) for e in detect(f"licence {value} valid")] == [("DRIVING_LICENCE", value)]


@pytest.mark.parametrize(
    "value",
    ["XX1420110062821", "MH1418990062821", "MH1420990062821", "MH1420110000000"],
)
def test_driving_licence_rejects_bad_state_year_serial(value):
    assert "DRIVING_LICENCE" not in types_in(f"code {value}")


def test_native_script_bank_account_context():
    acct = "0" + s.bank_account(RNG)
    assert types_in(f"मेरा खाता नंबर {acct} है") == ["BANK_ACCOUNT"]
    assert types_in(f"నా బ్యాంక్ ఖాతా నంబర్ {acct}") == ["BANK_ACCOUNT"]
