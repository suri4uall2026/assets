"""Unmask streamed replies, where a placeholder can arrive split across chunks."""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator
from typing import Any, Optional

from .guard import PIIGuard, Vault

# A string that could still grow into a placeholder: "<", "<PA", "<PAN_1", "< PAN_1 ".
_PARTIAL = re.compile(r"<\s*(?:[A-Z_]+\d*\s*)?")
_MAX_PLACEHOLDER = 48


class StreamUnmasker:
    """Restore PII in a token stream without ever emitting half a placeholder.

    Feed each chunk as it arrives; emit what ``feed`` returns. Call
    ``flush`` once the stream ends.

        unmasker = StreamUnmasker(vault)
        for chunk in stream:
            print(unmasker.feed(chunk), end="")
        print(unmasker.flush())
    """

    def __init__(self, vault: Vault) -> None:
        self.vault = vault
        self._buf = ""

    def feed(self, chunk: str) -> str:
        self._buf += chunk
        i = self._buf.rfind("<")
        tail = self._buf[i:] if i != -1 else ""
        if tail and ">" not in tail and len(tail) <= _MAX_PLACEHOLDER and _PARTIAL.fullmatch(tail):
            ready, self._buf = self._buf[:i], tail
        else:
            ready, self._buf = self._buf, ""
        return PIIGuard.unmask(ready, self.vault)

    def flush(self) -> str:
        ready, self._buf = self._buf, ""
        return PIIGuard.unmask(ready, self.vault)

    def unmask_iter(self, chunks: Iterable[str]) -> Iterator[str]:
        for chunk in chunks:
            out = self.feed(chunk)
            if out:
                yield out
        tail = self.flush()
        if tail:
            yield tail


def guarded_chat_stream(
    client: Any,
    guard: PIIGuard,
    messages: list[dict],
    vault: Optional[Vault] = None,
    **kwargs: Any,
) -> Iterator[str]:
    """Streaming version of :func:`~indic_pii_guard.guarded_chat`.

    Masks every message, calls ``chat.completions.create(stream=True)``, and
    yields reply text with PII restored. Pass your own ``vault`` to keep
    placeholders consistent across turns.
    """
    vault = vault if vault is not None else Vault()
    safe_messages = []
    for msg in messages:
        content = msg.get("content")
        if isinstance(content, str):
            msg = {**msg, "content": guard.mask(content, vault=vault).text}
        safe_messages.append(msg)

    stream = client.chat.completions.create(messages=safe_messages, stream=True, **kwargs)

    def texts() -> Iterator[str]:
        for event in stream:
            choices = getattr(event, "choices", None) or []
            if choices:
                delta = getattr(choices[0], "delta", None)
                text = getattr(delta, "content", None)
                if text:
                    yield text

    yield from StreamUnmasker(vault).unmask_iter(texts())
