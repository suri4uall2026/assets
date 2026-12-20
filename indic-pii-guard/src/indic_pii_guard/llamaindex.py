"""LlamaIndex integration: wrap any LLM so PII never reaches it.

    from llama_index.llms.openai import OpenAI
    from indic_pii_guard.llamaindex import PIIGuardLLM

    llm = PIIGuardLLM(OpenAI(model="..."))
    llm.complete("My PAN is ABCPE1234F, draft a note to my CA.")

    # Use it anywhere LlamaIndex takes an LLM, e.g. a query engine:
    index.as_query_engine(llm=llm)

Prompts and chat messages are masked before the wrapped LLM sees them, and
replies are unmasked, including streamed replies where a placeholder arrives
split across chunks.

Install with: pip install "indic-pii-guard[llamaindex]"
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Optional

from .guard import PIIGuard, Vault
from .stream import StreamUnmasker

try:
    from llama_index.core.base.llms.types import (
        ChatMessage,
        ChatResponse,
        ChatResponseAsyncGen,
        ChatResponseGen,
        CompletionResponse,
        CompletionResponseAsyncGen,
        CompletionResponseGen,
        LLMMetadata,
        MessageRole,
        TextBlock,
    )
    from llama_index.core.llms import LLM
    from pydantic import PrivateAttr
except ImportError as exc:  # pragma: no cover
    raise ImportError('The LlamaIndex integration needs: pip install "indic-pii-guard[llamaindex]"') from exc


def _map_text(message: ChatMessage, fn) -> ChatMessage:
    blocks = [TextBlock(text=fn(b.text)) if isinstance(b, TextBlock) else b for b in message.blocks]
    return message.model_copy(update={"blocks": blocks})


class PIIGuardLLM(LLM):
    """An LLM that masks Indian PII around another LlamaIndex LLM.

    Args:
        llm: the LlamaIndex LLM to protect.
        guard: the :class:`PIIGuard` to use (default: all rule-based types).
        vault: share one :class:`Vault` across calls to keep placeholders
            consistent in a conversation. By default each call gets its own.
    """

    _llm: Any = PrivateAttr()
    _guard: PIIGuard = PrivateAttr()
    _vault: Optional[Vault] = PrivateAttr(default=None)

    def __init__(self, llm: LLM, guard: Optional[PIIGuard] = None, vault: Optional[Vault] = None, **kwargs: Any):
        super().__init__(**kwargs)
        self._llm = llm
        self._guard = guard or PIIGuard()
        self._vault = vault

    @classmethod
    def class_name(cls) -> str:
        return "PIIGuardLLM"

    @property
    def metadata(self) -> LLMMetadata:
        return self._llm.metadata

    # -- helpers -------------------------------------------------------------

    def _new_vault(self) -> Vault:
        return self._vault if self._vault is not None else Vault()

    def _mask_messages(self, messages: Sequence[ChatMessage], vault: Vault) -> list[ChatMessage]:
        return [_map_text(m, lambda t: self._guard.mask(t, vault=vault).text) for m in messages]

    @staticmethod
    def _unmask_chat(resp: ChatResponse, vault: Vault) -> ChatResponse:
        return resp.model_copy(update={"message": _map_text(resp.message, lambda t: PIIGuard.unmask(t, vault))})

    # -- sync ------------------------------------------------------------------

    def chat(self, messages: Sequence[ChatMessage], **kwargs: Any) -> ChatResponse:
        vault = self._new_vault()
        resp = self._llm.chat(self._mask_messages(messages, vault), **kwargs)
        return self._unmask_chat(resp, vault)

    def complete(self, prompt: str, formatted: bool = False, **kwargs: Any) -> CompletionResponse:
        vault = self._new_vault()
        resp = self._llm.complete(self._guard.mask(prompt, vault=vault).text, formatted=formatted, **kwargs)
        return resp.model_copy(update={"text": PIIGuard.unmask(resp.text, vault)})

    def stream_chat(self, messages: Sequence[ChatMessage], **kwargs: Any) -> ChatResponseGen:
        vault = self._new_vault()
        inner = self._llm.stream_chat(self._mask_messages(messages, vault), **kwargs)

        def gen() -> ChatResponseGen:
            unmasker, text, raw = StreamUnmasker(vault), "", None
            for r in inner:
                delta = unmasker.feed(r.delta or "")
                text, raw = text + delta, r.raw
                yield ChatResponse(message=ChatMessage(role=MessageRole.ASSISTANT, content=text), delta=delta, raw=raw)
            tail = unmasker.flush()
            if tail:
                text += tail
                yield ChatResponse(message=ChatMessage(role=MessageRole.ASSISTANT, content=text), delta=tail, raw=raw)

        return gen()

    def stream_complete(self, prompt: str, formatted: bool = False, **kwargs: Any) -> CompletionResponseGen:
        vault = self._new_vault()
        inner = self._llm.stream_complete(self._guard.mask(prompt, vault=vault).text, formatted=formatted, **kwargs)

        def gen() -> CompletionResponseGen:
            unmasker, text, raw = StreamUnmasker(vault), "", None
            for r in inner:
                delta = unmasker.feed(r.delta or "")
                text, raw = text + delta, r.raw
                yield CompletionResponse(text=text, delta=delta, raw=raw)
            tail = unmasker.flush()
            if tail:
                text += tail
                yield CompletionResponse(text=text, delta=tail, raw=raw)

        return gen()

    # -- async -----------------------------------------------------------------

    async def achat(self, messages: Sequence[ChatMessage], **kwargs: Any) -> ChatResponse:
        vault = self._new_vault()
        resp = await self._llm.achat(self._mask_messages(messages, vault), **kwargs)
        return self._unmask_chat(resp, vault)

    async def acomplete(self, prompt: str, formatted: bool = False, **kwargs: Any) -> CompletionResponse:
        vault = self._new_vault()
        resp = await self._llm.acomplete(self._guard.mask(prompt, vault=vault).text, formatted=formatted, **kwargs)
        return resp.model_copy(update={"text": PIIGuard.unmask(resp.text, vault)})

    async def astream_chat(self, messages: Sequence[ChatMessage], **kwargs: Any) -> ChatResponseAsyncGen:
        vault = self._new_vault()
        inner = await self._llm.astream_chat(self._mask_messages(messages, vault), **kwargs)

        async def gen() -> ChatResponseAsyncGen:
            unmasker, text, raw = StreamUnmasker(vault), "", None
            async for r in inner:
                delta = unmasker.feed(r.delta or "")
                text, raw = text + delta, r.raw
                yield ChatResponse(message=ChatMessage(role=MessageRole.ASSISTANT, content=text), delta=delta, raw=raw)
            tail = unmasker.flush()
            if tail:
                text += tail
                yield ChatResponse(message=ChatMessage(role=MessageRole.ASSISTANT, content=text), delta=tail, raw=raw)

        return gen()

    async def astream_complete(self, prompt: str, formatted: bool = False, **kwargs: Any) -> CompletionResponseAsyncGen:
        vault = self._new_vault()
        inner = await self._llm.astream_complete(
            self._guard.mask(prompt, vault=vault).text, formatted=formatted, **kwargs
        )

        async def gen() -> CompletionResponseAsyncGen:
            unmasker, text, raw = StreamUnmasker(vault), "", None
            async for r in inner:
                delta = unmasker.feed(r.delta or "")
                text, raw = text + delta, r.raw
                yield CompletionResponse(text=text, delta=delta, raw=raw)
            tail = unmasker.flush()
            if tail:
                text += tail
                yield CompletionResponse(text=text, delta=tail, raw=raw)

        return gen()
