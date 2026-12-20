"""Drop-in helper: mask messages, call the model, unmask the reply."""

from __future__ import annotations

from typing import Any, Optional

from .guard import PIIGuard, Vault


def guarded_chat(
    client: Any,
    guard: PIIGuard,
    messages: list[dict],
    vault: Optional[Vault] = None,
    **kwargs: Any,
) -> tuple[str, Vault, Any]:
    """Run a Chat Completions call with PII masked on the way out.

    Every string ``content`` in ``messages`` is masked with one shared Vault,
    so the model sees consistent placeholders like ``<AADHAAR_1>``. The reply
    is unmasked before it is returned.

    Returns:
        (unmasked_reply, vault, raw_response). The raw response still holds
        placeholders, which makes it safe to log.
    """
    vault = vault if vault is not None else Vault()
    safe_messages = []
    for msg in messages:
        content = msg.get("content")
        if isinstance(content, str):
            msg = {**msg, "content": guard.mask(content, vault=vault).text}
        safe_messages.append(msg)

    response = client.chat.completions.create(messages=safe_messages, **kwargs)
    reply = response.choices[0].message.content or ""
    return guard.unmask(reply, vault), vault, response
