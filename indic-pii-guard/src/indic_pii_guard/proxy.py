"""OpenAI-compatible proxy that masks Indian PII on the way out.

Point any OpenAI SDK at this server instead of the real API and every chat
request is masked before it leaves, then unmasked in the reply. No code
changes beyond ``base_url``:

    indic-pii-guard serve --port 8787
    client = OpenAI(base_url="http://localhost:8787/v1")

The proxy stores no credentials: it forwards the caller's own
``Authorization`` header upstream. It never logs request or reply text.

Install with: pip install "indic-pii-guard[proxy]"
"""

from __future__ import annotations

import json
import os
from collections.abc import AsyncIterator
from typing import Any, Optional

from .guard import PIIGuard, Vault
from .stream import StreamUnmasker

try:
    import httpx
    from fastapi import FastAPI, Request
    from fastapi.responses import JSONResponse, Response, StreamingResponse
except ImportError as exc:  # pragma: no cover
    raise ImportError('The proxy needs extra packages: pip install "indic-pii-guard[proxy]"') from exc

DEFAULT_UPSTREAM = "https://api.openai.com/v1"
_FORWARD_HEADERS = ("authorization", "openai-organization", "openai-project", "api-key")


def _mask_messages(guard: PIIGuard, messages: list, vault: Vault) -> int:
    """Mask message text in place. Returns how many entities were masked."""
    count = 0
    for msg in messages:
        if not isinstance(msg, dict):
            continue
        content = msg.get("content")
        if isinstance(content, str):
            r = guard.mask(content, vault=vault)
            msg["content"], count = r.text, count + len(r.entities)
        elif isinstance(content, list):  # multi-part content: mask the text parts only
            for part in content:
                if isinstance(part, dict) and part.get("type") == "text" and isinstance(part.get("text"), str):
                    r = guard.mask(part["text"], vault=vault)
                    part["text"], count = r.text, count + len(r.entities)
    return count


def _unmask_completion(data: dict, vault: Vault) -> None:
    for choice in data.get("choices", []) or []:
        message = choice.get("message") or {}
        if isinstance(message.get("content"), str):
            message["content"] = PIIGuard.unmask(message["content"], vault)
        for call in message.get("tool_calls") or []:
            fn = call.get("function") or {}
            if isinstance(fn.get("arguments"), str):
                fn["arguments"] = PIIGuard.unmask(fn["arguments"], vault)


def create_app(
    upstream: Optional[str] = None,
    guard: Optional[PIIGuard] = None,
    transport: Optional[httpx.AsyncBaseTransport] = None,
    timeout: float = 600.0,
) -> FastAPI:
    """Build the proxy app.

    Args:
        upstream: base URL of the real API (default: ``INDIC_PII_GUARD_UPSTREAM``
            env var, else OpenAI). Any OpenAI-compatible server works.
        guard: the :class:`PIIGuard` to use (default: all rule-based types).
        transport: optional httpx transport, used in tests.
    """
    upstream = (upstream or os.environ.get("INDIC_PII_GUARD_UPSTREAM") or DEFAULT_UPSTREAM).rstrip("/")
    guard = guard or PIIGuard()
    app = FastAPI(title="indic-pii-guard proxy", docs_url=None, redoc_url=None)

    def client() -> httpx.AsyncClient:
        return httpx.AsyncClient(transport=transport, timeout=timeout)

    def forward_headers(request: Request) -> dict[str, str]:
        headers = {k: v for k, v in request.headers.items() if k.lower() in _FORWARD_HEADERS}
        headers["content-type"] = "application/json"
        return headers

    @app.get("/healthz")
    async def healthz() -> dict:
        return {"status": "ok", "upstream": upstream}

    @app.get("/v1/models")
    async def models(request: Request) -> Response:
        async with client() as c:
            r = await c.get(f"{upstream}/models", headers=forward_headers(request))
        return Response(r.content, status_code=r.status_code, media_type=r.headers.get("content-type"))

    @app.post("/v1/chat/completions")
    async def chat_completions(request: Request) -> Response:
        try:
            body: dict[str, Any] = await request.json()
        except json.JSONDecodeError:
            return JSONResponse({"error": {"message": "Request body must be JSON"}}, status_code=400)

        vault = Vault()
        masked = _mask_messages(guard, body.get("messages") or [], vault)
        headers = forward_headers(request)
        info = {"x-pii-guard-masked": str(masked)}

        if not body.get("stream"):
            async with client() as c:
                r = await c.post(f"{upstream}/chat/completions", headers=headers, json=body)
            if r.status_code != 200:
                return Response(r.content, status_code=r.status_code, media_type=r.headers.get("content-type"))
            data = r.json()
            _unmask_completion(data, vault)
            return JSONResponse(data, headers=info)

        async def events() -> AsyncIterator[bytes]:
            unmaskers: dict[tuple, StreamUnmasker] = {}
            last: Optional[dict] = None

            def unmasker(key: tuple) -> StreamUnmasker:
                if key not in unmaskers:
                    unmaskers[key] = StreamUnmasker(vault)
                return unmaskers[key]

            async with client() as c:
                async with c.stream("POST", f"{upstream}/chat/completions", headers=headers, json=body) as r:
                    if r.status_code != 200:
                        yield await r.aread()
                        return
                    async for line in r.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        payload = line[5:].strip()
                        if payload == "[DONE]":
                            # Emit anything still buffered before closing the stream.
                            for (idx, kind), u in unmaskers.items():
                                tail = u.flush()
                                if not tail or last is None:
                                    continue
                                if kind == "content":
                                    delta = {"content": tail}
                                else:
                                    call = {"index": int(kind[4:]), "function": {"arguments": tail}}
                                    delta = {"tool_calls": [call]}
                                extra = {**last, "choices": [{"index": idx, "delta": delta}]}
                                yield f"data: {json.dumps(extra, ensure_ascii=False)}\n\n".encode()
                            yield b"data: [DONE]\n\n"
                            return
                        try:
                            event = json.loads(payload)
                        except json.JSONDecodeError:
                            continue
                        last = {k: v for k, v in event.items() if k != "choices"}
                        for choice in event.get("choices") or []:
                            idx = choice.get("index", 0)
                            delta = choice.get("delta") or {}
                            if isinstance(delta.get("content"), str):
                                delta["content"] = unmasker((idx, "content")).feed(delta["content"])
                            for call in delta.get("tool_calls") or []:
                                fn = call.get("function") or {}
                                if isinstance(fn.get("arguments"), str):
                                    key = (idx, f"tool{call.get('index', 0)}")
                                    fn["arguments"] = unmasker(key).feed(fn["arguments"])
                        yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n".encode()

        return StreamingResponse(events(), media_type="text/event-stream", headers=info)

    return app


def serve(host: str = "127.0.0.1", port: int = 8787, upstream: Optional[str] = None) -> None:  # pragma: no cover
    import uvicorn

    uvicorn.run(create_app(upstream=upstream), host=host, port=port, log_level="info", access_log=False)
