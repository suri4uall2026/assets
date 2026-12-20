import asyncio
import random
from typing import Any

import pytest

pytest.importorskip("langchain_core")
from langchain_core.callbacks import CallbackManagerForLLMRun  # noqa: E402
from langchain_core.language_models import BaseChatModel  # noqa: E402
from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage, SystemMessage  # noqa: E402
from langchain_core.output_parsers import StrOutputParser  # noqa: E402
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult  # noqa: E402
from langchain_core.prompts import ChatPromptTemplate  # noqa: E402

from indic_pii_guard import Vault  # noqa: E402
from indic_pii_guard import synthetic as s  # noqa: E402
from indic_pii_guard.langchain import with_pii_guard  # noqa: E402

RNG = random.Random(9)


class EchoModel(BaseChatModel):
    """Replies 'saw: <last message>', records what it received, streams 2 chars at a time."""

    seen: list = []
    tool_args: Any = None

    @property
    def _llm_type(self) -> str:
        return "echo"

    def _reply(self, messages) -> AIMessage:
        self.seen.append(messages)
        last = messages[-1].content
        text = "saw: " + (last if isinstance(last, str) else str(last))
        if self.tool_args is not None:
            return AIMessage(content=text, tool_calls=[{"name": "f", "args": self.tool_args, "id": "1"}])
        return AIMessage(content=text)

    def _generate(self, messages, stop=None, run_manager: CallbackManagerForLLMRun | None = None, **kw):
        return ChatResult(generations=[ChatGeneration(message=self._reply(messages))])

    def _stream(self, messages, stop=None, run_manager=None, **kw):
        text = self._reply(messages).content
        for i in range(0, len(text), 2):
            yield ChatGenerationChunk(message=AIMessageChunk(content=text[i : i + 2]))


def test_invoke_with_string():
    pan = s.pan(RNG)
    model = EchoModel(seen=[])
    out = with_pii_guard(model).invoke(f"my PAN {pan}")
    assert model.seen[0][-1].content == "my PAN <PAN_1>"
    assert out.content == f"saw: my PAN {pan}"


def test_invoke_with_messages_and_multipart():
    a = s.aadhaar(RNG)
    model = EchoModel(seen=[])
    msgs = [
        SystemMessage(content="be brief"),
        HumanMessage(
            content=[{"type": "text", "text": f"Aadhaar {a}"}, {"type": "image_url", "image_url": {"url": "u"}}]
        ),
    ]
    with_pii_guard(model).invoke(msgs)
    sent = model.seen[0][-1].content
    assert sent[0]["text"] == "Aadhaar <AADHAAR_1>" and sent[1]["type"] == "image_url"


def test_prompt_chain_with_dict_input_and_parser():
    phone = "9876543210"
    model = EchoModel(seen=[])
    chain = ChatPromptTemplate.from_messages([("human", "Customer says: {ticket}")]) | model | StrOutputParser()
    out = with_pii_guard(chain).invoke({"ticket": f"call {phone}"})
    assert model.seen[0][-1].content == "Customer says: call <PHONE_1>"
    assert out == f"saw: Customer says: call {phone}"


def test_tool_call_args_unmasked():
    pan = s.pan(RNG)
    model = EchoModel(seen=[], tool_args={"pan": "<PAN_1>", "nested": ["<PAN_1>"]})
    out = with_pii_guard(model).invoke(f"file for {pan}")
    assert out.tool_calls[0]["args"] == {"pan": pan, "nested": [pan]}


def test_stream_restores_split_placeholders():
    pan = s.pan(RNG)
    model = EchoModel(seen=[])
    chunks = list(with_pii_guard(model).stream(f"PAN {pan}"))
    assert all("<PA" not in c.content for c in chunks)
    assert "".join(c.content for c in chunks) == f"saw: PAN {pan}"


def test_stream_through_str_parser():
    pan = s.pan(RNG)
    chain = EchoModel(seen=[]) | StrOutputParser()
    assert "".join(with_pii_guard(chain).stream(f"PAN {pan}")) == f"saw: PAN {pan}"


def test_async_invoke_and_stream():
    pan = s.pan(RNG)
    guarded = with_pii_guard(EchoModel(seen=[]))

    async def run():
        out = await guarded.ainvoke(f"PAN {pan}")
        parts = [c.content async for c in guarded.astream(f"PAN {pan}")]
        return out, parts

    out, parts = asyncio.run(run())
    assert out.content == f"saw: PAN {pan}"
    assert "".join(parts) == f"saw: PAN {pan}"


def test_shared_vault_keeps_placeholders_consistent():
    model = EchoModel(seen=[])
    guarded = with_pii_guard(model, vault=Vault())
    guarded.invoke("call 9876543210")
    guarded.invoke("again +91 98765 43210")
    assert model.seen[0][-1].content == "call <PHONE_1>"
    assert model.seen[1][-1].content == "again <PHONE_1>"
