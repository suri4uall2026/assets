# Drop-in masking proxy for OpenAI-compatible APIs.
#   docker run --rm -p 8787:8787 ghcr.io/suri4uall2026/indic-pii-guard
#   client = OpenAI(base_url="http://localhost:8787/v1")
FROM python:3.12-slim

ARG VERSION
LABEL org.opencontainers.image.title="indic-pii-guard" \
      org.opencontainers.image.description="OpenAI-compatible proxy that masks Indian PII before it reaches an LLM" \
      org.opencontainers.image.source="https://github.com/suri4uall2026/assets" \
      org.opencontainers.image.documentation="https://suri4uall2026.github.io/assets/python/proxy/" \
      org.opencontainers.image.licenses="MIT"

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN pip install "indic-pii-guard[proxy]==${VERSION}" \
 && useradd --create-home --uid 10001 app
USER app

EXPOSE 8787
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8787/healthz')" || exit 1

# Inside a container the proxy must listen on all interfaces; publish the port
# only on a private network or localhost (-p 127.0.0.1:8787:8787).
ENTRYPOINT ["indic-pii-guard", "serve", "--host", "0.0.0.0", "--port", "8787"]
