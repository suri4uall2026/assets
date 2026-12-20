import json
import random

import httpx
import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from indic_pii_guard import synthetic as s  # noqa: E402
from indic_pii_guard.proxy import create_app  # noqa: E402

RNG = random.Random(5)
UP = "https://upstream.test/v1"


def completion(content, tool_args=None):
    msg = {"role": "assistant", "content": content}
    if tool_args is not None:
        msg["tool_calls"] = [{"id": "c1", "type": "function", "function": {"name": "f", "arguments": tool_args}}]
    return {"id": "x", "object": "chat.completion", "choices": [{"index": 0, "message": msg}]}


def make(handler):
    seen = {}

    async def wrapped(request: httpx.Request):
        seen["url"] = str(request.url)
        seen["headers"] = dict(request.headers)
        seen["body"] = json.loads(request.content) if request.content else None
        return await handler(request, seen)

    app = create_app(upstream=UP, transport=httpx.MockTransport(wrapped))
    return TestClient(app), seen


def test_non_stream_masks_request_and_unmasks_reply():
    pan, aadhaar = s.pan(RNG), s.aadhaar(RNG)

    async def handler(request, seen):
        user = seen["body"]["messages"][-1]["content"]
        assert pan not in user and aadhaar not in user
        return httpx.Response(200, json=completion("Noted <PAN_1> and <AADHAAR_1>."))

    client, seen = make(handler)
    r = client.post(
        "/v1/chat/completions",
        json={"model": "m", "messages": [{"role": "user", "content": f"PAN {pan}, Aadhaar {aadhaar}"}]},
        headers={"Authorization": "Bearer test-key", "Cookie": "secret=1"},
    )
    assert r.status_code == 200
    assert r.json()["choices"][0]["message"]["content"] == f"Noted {pan} and {aadhaar}."
    assert r.headers["x-pii-guard-masked"] == "2"
    assert seen["url"] == f"{UP}/chat/completions"
    assert seen["headers"]["authorization"] == "Bearer test-key"
    assert "cookie" not in seen["headers"]
    assert seen["body"]["messages"][-1]["content"] == "PAN <PAN_1>, Aadhaar <AADHAAR_1>"


def test_multipart_content_and_tool_args():
    phone = "9876543210"

    async def handler(request, seen):
        parts = seen["body"]["messages"][0]["content"]
        assert parts[0]["text"] == "call <PHONE_1>"
        assert parts[1] == {"type": "image_url", "image_url": {"url": "https://x.test/a.png"}}
        return httpx.Response(200, json=completion(None, tool_args='{"phone": "<PHONE_1>"}'))

    client, _ = make(handler)
    content = [
        {"type": "text", "text": f"call {phone}"},
        {"type": "image_url", "image_url": {"url": "https://x.test/a.png"}},
    ]
    r = client.post("/v1/chat/completions", json={"model": "m", "messages": [{"role": "user", "content": content}]})
    args = r.json()["choices"][0]["message"]["tool_calls"][0]["function"]["arguments"]
    assert json.loads(args) == {"phone": phone}


def test_upstream_error_passes_through():
    async def handler(request, seen):
        return httpx.Response(401, json={"error": {"message": "bad key"}})

    client, _ = make(handler)
    r = client.post("/v1/chat/completions", json={"model": "m", "messages": []})
    assert r.status_code == 401 and r.json()["error"]["message"] == "bad key"


def sse(events):
    lines = [f"data: {json.dumps(e)}\n\n" for e in events] + ["data: [DONE]\n\n"]
    return "".join(lines).encode()


def chunk(text):
    return {"id": "x", "object": "chat.completion.chunk", "choices": [{"index": 0, "delta": {"content": text}}]}


def test_streaming_split_placeholder_and_trailing_flush():
    pan = s.pan(RNG)

    async def handler(request, seen):
        assert seen["body"]["stream"] is True
        body = sse([chunk("PAN "), chunk("<PA"), chunk("N_1"), chunk("> ok "), chunk("<")])
        return httpx.Response(200, content=body, headers={"content-type": "text/event-stream"})

    client, _ = make(handler)
    with client.stream(
        "POST",
        "/v1/chat/completions",
        json={"model": "m", "stream": True, "messages": [{"role": "user", "content": f"PAN {pan}"}]},
    ) as r:
        raw = "".join(r.iter_text())

    texts = []
    for line in raw.splitlines():
        if line.startswith("data: ") and line != "data: [DONE]":
            texts.append(json.loads(line[6:])["choices"][0]["delta"].get("content", ""))
    assert all("<PA" not in t for t in texts)
    assert "".join(texts) == f"PAN {pan} ok <"
    assert raw.rstrip().endswith("data: [DONE]")


def test_models_and_health():
    async def handler(request, seen):
        return httpx.Response(200, json={"data": [{"id": "m"}]})

    client, seen = make(handler)
    assert client.get("/v1/models").json()["data"][0]["id"] == "m"
    assert seen["url"] == f"{UP}/models"
    assert client.get("/healthz").json()["status"] == "ok"


def test_bad_json():
    async def handler(request, seen):  # pragma: no cover
        raise AssertionError("should not be called")

    client, _ = make(handler)
    r = client.post("/v1/chat/completions", content=b"not json", headers={"content-type": "application/json"})
    assert r.status_code == 400
