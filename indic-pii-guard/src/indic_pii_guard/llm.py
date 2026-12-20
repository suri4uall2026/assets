"""LLM layer: detect free-text PII (names, addresses, dates of birth).

Works with any OpenAI-compatible Chat Completions endpoint: OpenAI, Azure
OpenAI, or a local server such as Ollama or vLLM. For the strongest privacy,
point it at a local model, because this step has to read the names it masks.

The rule layer always runs first, so Aadhaar, PAN, phone numbers and the
other structured identifiers are already placeholders before this text is
sent anywhere.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any, Iterable, Optional

from .rules import Entity

DEFAULT_TYPES = ("PERSON", "ADDRESS", "DATE_OF_BIRTH")

SYSTEM_PROMPT = """You find personal data in text written by Indian users.
The text may mix English, Hindi, Telugu, Tamil or other Indian languages, in
native script or romanised (e.g. Hinglish).

Return JSON only: {{"entities": [{{"text": "<exact substring>", "type": "<TYPE>"}}]}}
Allowed types: {types}.

Rules:
- "text" must be copied exactly as it appears, including script and spelling.
- PERSON: names of real individuals. Not brands, deities, or public places.
- ADDRESS: house/flat numbers, streets, colonies, localities that point to where
  someone lives or works. Not just a city or state on its own.
- DATE_OF_BIRTH: a date stated as someone's birth date.
- Ignore anything in angle-bracket placeholders like <PAN_1>.
- If nothing is found, return {{"entities": []}}."""


class LLMDetector:
    """Detect contextual PII with an OpenAI-compatible model.

    Args:
        client: an ``openai.OpenAI`` client (or anything with the same
            ``chat.completions.create`` interface). If omitted, one is created
            from the ``OPENAI_API_KEY`` and optional ``OPENAI_BASE_URL``
            environment variables.
        model: model name. Defaults to the ``INDIC_PII_GUARD_MODEL`` env var.
        types: entity types to ask for.
    """

    def __init__(
        self,
        client: Any = None,
        model: Optional[str] = None,
        types: Iterable[str] = DEFAULT_TYPES,
    ) -> None:
        if client is None:
            try:
                from openai import OpenAI
            except ImportError as exc:  # pragma: no cover
                raise ImportError("The LLM layer needs the openai package: pip install 'indic-pii-guard[llm]'") from exc
            client = OpenAI()  # reads OPENAI_API_KEY / OPENAI_BASE_URL
        self.client = client
        self.model = model or os.environ.get("INDIC_PII_GUARD_MODEL")
        if not self.model:
            raise ValueError("Pass model=... or set INDIC_PII_GUARD_MODEL")
        self.types = tuple(types)

    def _ask(self, text: str) -> list[dict]:
        resp = self.client.chat.completions.create(
            model=self.model,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT.format(types=", ".join(self.types))},
                {"role": "user", "content": text},
            ],
        )
        content = resp.choices[0].message.content or "{}"
        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            return []
        items = data.get("entities", []) if isinstance(data, dict) else []
        return [i for i in items if isinstance(i, dict)]

    def detect(self, text: str) -> list[Entity]:
        """Return spans for every occurrence of each entity the model reports."""
        if not text.strip():
            return []
        entities: list[Entity] = []
        seen: set[tuple[int, int]] = set()
        for item in self._ask(text):
            value, etype = str(item.get("text", "")).strip(), str(item.get("type", "")).upper()
            if not value or etype not in self.types:
                continue
            # The model may hallucinate text; only keep exact matches.
            for m in re.finditer(re.escape(value), text):
                if (m.start(), m.end()) not in seen:
                    seen.add((m.start(), m.end()))
                    entities.append(Entity(etype, m.start(), m.end(), value, source="llm"))
        return entities
