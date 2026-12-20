import asyncio
import random
from typing import Any

import pytest

pytest.importorskip("llama_index.core")
from llama_index.core.base.llms.types import (  # noqa: E402
    ChatMessage,
    CompletionResponse,
    CompletionResponseGen,
    LLMMetadata,
    TextBlock,
)
from llama_index.core.llms import CustomLLM  # noqa: E402
from llama_index.core.llms.callbacks import llm_completion_callback  # noqa: E402

from indic_pii_guard import Vault  # noqa: E402
from indic_pii_guard import synthetic as s  # noqa: E402
from indic_pii_guard.llamaindex import PIIGuardLLM  # noqa: E402

RNG = random.Random(13)


class EchoLLM(CustomLLM):
    """Completes with 'saw: <prompt>', records prompts, streams 2 characters at a time."""

    seen: list = []

    @property
    def metadata(self) -> LLMMetadata:
        return LLMMetadata(model_name="echo")

    @llm_completion_callback()
    def complete(self, prompt: str, formatted: bool = False, **kwargs: Any) -> CompletionResponse:
        self.seen.append(prompt)
        return CompletionResponse(text="saw: " + prompt)

    @llm_completion_callback()
    def stream_complete(self, prompt: str, formatted: bool = False, **kwargs: Any) -> CompletionResponseGen:
        self.seen.append(prompt)
        text = "saw: " + prompt

        def gen():
            out = ""
            for i in range(0, len(text), 2):
                out += text[i : i + 2]
                yield CompletionResponse(text=out, delta=text[i : i + 2])

        return gen()


def test_complete():
    pan = s.pan(RNG)
    inner = EchoLLM(seen=[])
    out = PIIGuardLLM(inner).complete(f"PAN {pan}")
    assert inner.seen == ["PAN <PAN_1>"]
    assert out.text == f"saw: PAN {pan}"


def test_chat_masks_every_text_block():
    a, phone = s.aadhaar(RNG), "9876543210"
    inner = EchoLLM(seen=[])
    msgs = [
        ChatMessage(role="system", content="be brief"),
        ChatMessage(role="user", blocks=[TextBlock(text=f"Aadhaar {a}"), TextBlock(text=f"call {phone}")]),
    ]
    out = PIIGuardLLM(inner).chat(msgs)
    assert a not in inner.seen[0] and phone not in inner.seen[0]
    assert "<AADHAAR_1>" in inner.seen[0] and "<PHONE_1>" in inner.seen[0]
    assert a in out.message.content and phone in out.message.content


def test_stream_complete_restores_split_placeholders():
    pan = s.pan(RNG)
    chunks = list(PIIGuardLLM(EchoLLM(seen=[])).stream_complete(f"PAN {pan}"))
    assert all("<PA" not in c.delta for c in chunks)
    assert "".join(c.delta for c in chunks) == f"saw: PAN {pan}"
    assert chunks[-1].text == f"saw: PAN {pan}"


def test_stream_chat():
    pan = s.pan(RNG)
    chunks = list(PIIGuardLLM(EchoLLM(seen=[])).stream_chat([ChatMessage(role="user", content=f"PAN {pan}")]))
    assert all("<PA" not in (c.delta or "") for c in chunks)
    assert pan in chunks[-1].message.content


def test_async_paths():
    pan = s.pan(RNG)
    llm = PIIGuardLLM(EchoLLM(seen=[]))

    async def run():
        a = await llm.acomplete(f"PAN {pan}")
        b = await llm.achat([ChatMessage(role="user", content=f"PAN {pan}")])
        c = [r.delta async for r in await llm.astream_complete(f"PAN {pan}")]
        d = [r async for r in await llm.astream_chat([ChatMessage(role="user", content=f"PAN {pan}")])]
        return a, b, c, d

    a, b, c, d = asyncio.run(run())
    assert a.text == f"saw: PAN {pan}"
    assert pan in b.message.content
    assert "".join(c) == f"saw: PAN {pan}"
    assert pan in d[-1].message.content


def test_shared_vault_and_metadata():
    inner = EchoLLM(seen=[])
    llm = PIIGuardLLM(inner, vault=Vault())
    llm.complete("call 9876543210")
    llm.complete("again +91 98765 43210")
    assert inner.seen == ["call <PHONE_1>", "again <PHONE_1>"]
    assert llm.metadata.model_name == "echo"
