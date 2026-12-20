"""LangChain integration: wrap any chat model or chain so PII never reaches it.

    from langchain_openai import ChatOpenAI
    from indic_pii_guard.langchain import with_pii_guard

    llm = with_pii_guard(ChatOpenAI(model="..."))
    llm.invoke("My PAN is ABCPE1234F, draft a note to my CA.")

The wrapper masks the input (a string, messages, a prompt value, or a dict of
chain inputs), runs the wrapped runnable, and unmasks the output: message
text, tool-call arguments, strings and dicts. ``.stream()`` and
``.astream()`` restore placeholders that arrive split across chunks.

Install with: pip install "indic-pii-guard[langchain]"
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from typing import Any, Optional

from .guard import PIIGuard, Vault
from .stream import StreamUnmasker

try:
    from langchain_core.messages import AIMessageChunk, BaseMessage
    from langchain_core.prompt_values import PromptValue
    from langchain_core.runnables import Runnable, RunnableConfig
except ImportError as exc:  # pragma: no cover
    raise ImportError('The LangChain integration needs: pip install "indic-pii-guard[langchain]"') from exc


def _mask_content(guard: PIIGuard, content: Any, vault: Vault) -> Any:
    if isinstance(content, str):
        return guard.mask(content, vault=vault).text
    if isinstance(content, list):  # multi-part message content
        out = []
        for part in content:
            if isinstance(part, str):
                out.append(guard.mask(part, vault=vault).text)
            elif isinstance(part, dict) and part.get("type") == "text" and isinstance(part.get("text"), str):
                out.append({**part, "text": guard.mask(part["text"], vault=vault).text})
            else:
                out.append(part)
        return out
    return content


def _mask_input(guard: PIIGuard, value: Any, vault: Vault) -> Any:
    if isinstance(value, str):
        return guard.mask(value, vault=vault).text
    if isinstance(value, BaseMessage):
        return value.model_copy(update={"content": _mask_content(guard, value.content, vault)})
    if isinstance(value, PromptValue):
        return [_mask_input(guard, m, vault) for m in value.to_messages()]
    if isinstance(value, dict):
        return {k: _mask_input(guard, v, vault) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return type(value)(_mask_input(guard, v, vault) for v in value)
    return value


def _unmask_value(value: Any, vault: Vault) -> Any:
    if isinstance(value, str):
        return PIIGuard.unmask(value, vault)
    if isinstance(value, BaseMessage):
        update: dict[str, Any] = {"content": _unmask_value(value.content, vault)}
        tool_calls = getattr(value, "tool_calls", None)
        if tool_calls:
            update["tool_calls"] = [{**tc, "args": _unmask_value(tc.get("args"), vault)} for tc in tool_calls]
        return value.model_copy(update=update)
    if isinstance(value, dict):
        return {k: _unmask_value(v, vault) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return type(value)(_unmask_value(v, vault) for v in value)
    return value


class PIIGuardRunnable(Runnable):
    """A runnable that masks PII around another runnable.

    Args:
        runnable: the chat model or chain to protect.
        guard: the :class:`PIIGuard` to use (default: all rule-based types).
        vault: share one :class:`Vault` across calls to keep placeholders
            consistent in a conversation. By default each call gets its own.
    """

    def __init__(self, runnable: Runnable, guard: Optional[PIIGuard] = None, vault: Optional[Vault] = None) -> None:
        self.runnable = runnable
        self.guard = guard or PIIGuard()
        self.vault = vault

    @property
    def InputType(self) -> Any:  # noqa: N802 (LangChain API name)
        return self.runnable.InputType

    @property
    def OutputType(self) -> Any:  # noqa: N802
        return self.runnable.OutputType

    def _vault(self) -> Vault:
        return self.vault if self.vault is not None else Vault()

    def invoke(self, input: Any, config: Optional[RunnableConfig] = None, **kwargs: Any) -> Any:
        vault = self._vault()
        result = self.runnable.invoke(_mask_input(self.guard, input, vault), config, **kwargs)
        return _unmask_value(result, vault)

    async def ainvoke(self, input: Any, config: Optional[RunnableConfig] = None, **kwargs: Any) -> Any:
        vault = self._vault()
        result = await self.runnable.ainvoke(_mask_input(self.guard, input, vault), config, **kwargs)
        return _unmask_value(result, vault)

    @staticmethod
    def _process(chunk: Any, unmasker: StreamUnmasker) -> Any:
        if isinstance(chunk, str):
            return unmasker.feed(chunk)
        if isinstance(chunk, AIMessageChunk) and isinstance(chunk.content, str):
            return chunk.model_copy(update={"content": unmasker.feed(chunk.content)})
        return chunk

    @staticmethod
    def _tail(unmasker: StreamUnmasker, saw_message: bool) -> Any:
        tail = unmasker.flush()
        if not tail:
            return None
        return AIMessageChunk(content=tail) if saw_message else tail

    def stream(self, input: Any, config: Optional[RunnableConfig] = None, **kwargs: Any) -> Iterator[Any]:
        vault = self._vault()
        unmasker = StreamUnmasker(vault)
        saw_message = False
        for chunk in self.runnable.stream(_mask_input(self.guard, input, vault), config, **kwargs):
            saw_message = saw_message or isinstance(chunk, AIMessageChunk)
            yield self._process(chunk, unmasker)
        tail = self._tail(unmasker, saw_message)
        if tail is not None:
            yield tail

    async def astream(self, input: Any, config: Optional[RunnableConfig] = None, **kwargs: Any) -> AsyncIterator[Any]:
        vault = self._vault()
        unmasker = StreamUnmasker(vault)
        saw_message = False
        async for chunk in self.runnable.astream(_mask_input(self.guard, input, vault), config, **kwargs):
            saw_message = saw_message or isinstance(chunk, AIMessageChunk)
            yield self._process(chunk, unmasker)
        tail = self._tail(unmasker, saw_message)
        if tail is not None:
            yield tail


def with_pii_guard(runnable: Runnable, guard: Optional[PIIGuard] = None, vault: Optional[Vault] = None) -> Runnable:
    """Wrap a LangChain chat model or chain so it never sees Indian PII."""
    return PIIGuardRunnable(runnable, guard=guard, vault=vault)
