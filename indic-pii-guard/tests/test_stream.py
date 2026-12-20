import random
from types import SimpleNamespace

import pytest

from indic_pii_guard import PIIGuard, StreamUnmasker, Vault, guarded_chat_stream
from indic_pii_guard import synthetic as s

RNG = random.Random(11)


def make_vault():
    g = PIIGuard()
    pan, phone = s.pan(RNG), "9876543210"
    m = g.mask(f"PAN {pan} phone {phone}")
    return m.vault, pan, phone


def chunks_of(text, size):
    return [text[i : i + size] for i in range(0, len(text), size)]


@pytest.mark.parametrize("size", [1, 2, 3, 5, 7, 50])
def test_placeholders_split_across_chunks(size):
    vault, pan, phone = make_vault()
    reply = "Your PAN <PAN_1> and phone <PHONE_1> are saved."
    out = "".join(StreamUnmasker(vault).unmask_iter(chunks_of(reply, size)))
    assert out == f"Your PAN {pan} and phone {phone} are saved."


def test_every_split_point():
    vault, pan, _ = make_vault()
    reply = "a<PAN_1>b"
    for cut in range(len(reply) + 1):
        u = StreamUnmasker(vault)
        out = u.feed(reply[:cut]) + u.feed(reply[cut:]) + u.flush()
        assert out == f"a{pan}b", cut


def test_never_emits_partial_placeholder():
    vault, _, _ = make_vault()
    u = StreamUnmasker(vault)
    emitted = [u.feed(c) for c in "see <PAN_1> ok"]
    assert all("<" not in e for e in emitted)


def test_plain_angle_brackets_pass_through():
    u = StreamUnmasker(Vault())
    assert u.feed("if a < b then") == "if a < b then"
    assert u.feed("x <") == "x "
    assert u.flush() == "<"


def test_unknown_placeholder_kept():
    u = StreamUnmasker(Vault())
    assert "".join(u.unmask_iter(["<PAN_", "9>"])) == "<PAN_9>"


def test_guarded_chat_stream():
    pan = s.pan(RNG)
    seen = {}

    def create(**kwargs):
        seen.update(kwargs)
        user = kwargs["messages"][-1]["content"]
        assert pan not in user and kwargs["stream"] is True
        pieces = ["Saved ", "<PA", "N_1", ">", " for you."]
        return iter(
            [SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=p))]) for p in pieces]
            + [SimpleNamespace(choices=[])]  # e.g. a final usage-only event
        )

    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    out = "".join(guarded_chat_stream(client, PIIGuard(), [{"role": "user", "content": f"PAN {pan}"}], model="m"))
    assert out == f"Saved {pan} for you."
    assert seen["model"] == "m"
