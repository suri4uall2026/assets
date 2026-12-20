"""Mask PII, call OpenAI, unmask the reply.

    pip install "indic-pii-guard[llm]"
    export OPENAI_API_KEY=...            # never commit this
    export INDIC_PII_GUARD_MODEL=<model name>
    python examples/openai_chat.py
"""

import os

from openai import OpenAI

from indic_pii_guard import PIIGuard, guarded_chat

client = OpenAI()
guard = PIIGuard()  # rule layer only: nothing extra leaves your machine

user_text = (
    "Hi, my PAN is ABCPE1234F and my number is +91 98765 43210. "
    "Please draft a short email asking my CA to file my return."
)

reply, vault, raw = guarded_chat(
    client,
    guard,
    [{"role": "user", "content": user_text}],
    model=os.environ["INDIC_PII_GUARD_MODEL"],
)

print("What the model saw:\n ", guard.mask(user_text).text)
print("\nReply (PII restored locally):\n ", reply)
