"""indic-pii-guard: mask Indian PII before it reaches an LLM."""

__version__ = "0.2.0"

from .chat import guarded_chat
from .guard import MaskResult, PIIGuard, Vault
from .rules import ALL_TYPES, Entity, detect
from .stream import StreamUnmasker, guarded_chat_stream

__all__ = [
    "ALL_TYPES",
    "Entity",
    "MaskResult",
    "PIIGuard",
    "StreamUnmasker",
    "Vault",
    "detect",
    "guarded_chat",
    "guarded_chat_stream",
    "__version__",
]
