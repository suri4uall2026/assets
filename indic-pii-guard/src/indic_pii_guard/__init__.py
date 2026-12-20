"""indic-pii-guard: mask Indian PII before it reaches an LLM."""

__version__ = "0.1.0"

from .chat import guarded_chat
from .guard import MaskResult, PIIGuard, Vault
from .rules import ALL_TYPES, Entity, detect

__all__ = [
    "ALL_TYPES",
    "Entity",
    "MaskResult",
    "PIIGuard",
    "Vault",
    "detect",
    "guarded_chat",
    "__version__",
]
