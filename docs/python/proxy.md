# Proxy server

Already have an app that calls OpenAI? Run the proxy and change one line. No other
code changes.

```bash
pip install "indic-pii-guard[proxy]"
indic-pii-guard serve --port 8787
```

```python
client = OpenAI(base_url="http://localhost:8787/v1")  # everything else stays the same
```

It works with any OpenAI-compatible SDK in any language: Python, Node, Go, curl.

## With Docker

No Python needed:

```bash
docker run --rm -p 127.0.0.1:8787:8787 ghcr.io/suri4uall2026/indic-pii-guard
# with another upstream:
docker run --rm -p 127.0.0.1:8787:8787 -e INDIC_PII_GUARD_UPSTREAM=https://your-endpoint/v1 \
  ghcr.io/suri4uall2026/indic-pii-guard
```

The image runs as a non-root user and has a health check on `/healthz`. Images
are tagged with each release version and `latest`, for `amd64` and `arm64`.

## What it does

- Masks every chat request before it leaves: plain text and the text parts of
  multi-part messages.
- Unmasks every reply, **streamed or not**, including **tool-call arguments**.
- Adds an `x-pii-guard-masked` response header with the number of values masked.

## Options

| Flag | Default | Meaning |
|---|---|---|
| `--host` | `127.0.0.1` | Interface to bind to |
| `--port` | `8787` | Port |
| `--upstream` | OpenAI | Any OpenAI-compatible base URL (Azure, vLLM, ...). Also `INDIC_PII_GUARD_UPSTREAM`. |

## Security

- **No stored credentials.** Your app's own `Authorization` header is passed
  through; the proxy keeps nothing.
- **Nothing retained.** Each request gets a fresh vault, and request and reply
  text is never logged.
- It binds to `127.0.0.1` by default. If you run it elsewhere, keep it on a
  private network.
