"""Reversible masking: swap PII for placeholders, then restore it later."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Iterable, Optional

from . import rules
from .rules import Entity

if TYPE_CHECKING:  # pragma: no cover
    from .llm import LLMDetector

_PLACEHOLDER_RE = re.compile(r"<\s*([A-Z_]+)_(\d+)\s*>")
_PROTECTED_RE = re.compile(r"<\s*[A-Z_]+_\d+\s*>|\[[A-Z_]+\]")
_NUMERIC_TYPES = {"AADHAAR", "CARD", "PHONE", "BANK_ACCOUNT", "PIN_CODE"}


def _normalize(entity_type: str, value: str) -> str:
    """Same real-world value -> same key, whatever the spacing or case."""
    if entity_type == "PHONE":
        d = re.sub(r"\D", "", value)
        return d[-10:]
    if entity_type in _NUMERIC_TYPES:
        return re.sub(r"\D", "", value)
    if entity_type in {"EMAIL", "UPI_ID"}:
        return value.lower()
    if entity_type in {"PERSON", "ADDRESS", "LOCATION", "ORGANIZATION", "DATE_OF_BIRTH"}:
        return " ".join(value.split()).lower()
    return re.sub(r"[\s-]", "", value.upper())


@dataclass
class Vault:
    """Placeholder <-> original value store.

    Reuse one Vault across a conversation so the same person or number
    always maps to the same placeholder. Keep it in memory only: it holds
    the raw PII.
    """

    _by_key: dict[tuple[str, str], str] = field(default_factory=dict)
    _originals: dict[str, str] = field(default_factory=dict)
    _counters: dict[str, int] = field(default_factory=dict)

    def placeholder_for(self, entity_type: str, value: str) -> str:
        key = (entity_type, _normalize(entity_type, value))
        if key not in self._by_key:
            n = self._counters.get(entity_type, 0) + 1
            self._counters[entity_type] = n
            ph = f"<{entity_type}_{n}>"
            self._by_key[key] = ph
            self._originals[ph] = value
        return self._by_key[key]

    def original(self, placeholder: str) -> Optional[str]:
        return self._originals.get(placeholder)

    @property
    def mapping(self) -> dict[str, str]:
        return dict(self._originals)

    def __len__(self) -> int:
        return len(self._originals)


@dataclass
class MaskResult:
    text: str
    entities: list[Entity]
    vault: Vault

    @property
    def mapping(self) -> dict[str, str]:
        return self.vault.mapping


class PIIGuard:
    """Mask Indian PII before text reaches an LLM, and restore it after.

    Args:
        types: rule-based entity types to detect (default: all).
        llm: optional :class:`~indic_pii_guard.llm.LLMDetector` for names,
            addresses and other free-text PII. It only ever sees text that
            the rule layer has already masked.
        mode: ``"placeholder"`` (reversible, default) or ``"redact"``.
    """

    def __init__(
        self,
        types: Optional[Iterable[str]] = None,
        llm: "Optional[LLMDetector]" = None,
        mode: str = "placeholder",
    ) -> None:
        if mode not in {"placeholder", "redact"}:
            raise ValueError("mode must be 'placeholder' or 'redact'")
        self.types = tuple(types) if types is not None else None
        self.llm = llm
        self.mode = mode
        if self.types is not None:
            rules.detect("", self.types)  # validate names early

    # -- detection ---------------------------------------------------------

    def detect(self, text: str) -> list[Entity]:
        """Rule-based entities only (no network)."""
        return rules.detect(text, self.types)

    # -- masking -----------------------------------------------------------

    def _replace(self, text: str, entities: list[Entity], vault: Vault) -> str:
        out, pos = [], 0
        for e in sorted(entities, key=lambda e: e.start):
            out.append(text[pos : e.start])
            if self.mode == "redact":
                out.append(f"[{e.type}]")
            else:
                out.append(vault.placeholder_for(e.type, e.text))
            pos = e.end
        out.append(text[pos:])
        return "".join(out)

    def mask(self, text: str, vault: Optional[Vault] = None) -> MaskResult:
        vault = vault if vault is not None else Vault()
        found = self.detect(text)
        masked = self._replace(text, found, vault)

        if self.llm is not None:
            protected = [(m.start(), m.end()) for m in _PROTECTED_RE.finditer(masked)]
            llm_entities = [e for e in self.llm.detect(masked) if all(e.end <= s or e.start >= t for s, t in protected)]
            llm_entities = rules.resolve_overlaps([(0, e) for e in llm_entities])
            masked = self._replace(masked, llm_entities, vault)
            found = found + llm_entities

        return MaskResult(text=masked, entities=found, vault=vault)

    @staticmethod
    def unmask(text: str, vault: Vault) -> str:
        """Put original values back. Tolerates ``< PAN_1 >`` style spacing."""

        def sub(m: re.Match) -> str:
            ph = f"<{m.group(1)}_{m.group(2)}>"
            original = vault.original(ph)
            return original if original is not None else m.group(0)

        return _PLACEHOLDER_RE.sub(sub, text)
