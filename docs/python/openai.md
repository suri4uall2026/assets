# With OpenAI

`guarded_chat` masks every message, calls the model, and unmasks the reply:

```python
from openai import OpenAI
from indic_pii_guard import PIIGuard, guarded_chat

reply, vault, raw = guarded_chat(
    OpenAI(),
    PIIGuard(),
    [{"role": "user", "content": "My PAN is ABCPE1234F, draft a note to my CA."}],
    model="<your model>",
)
```

- `reply` has the real values restored, ready to show your user.
- `raw` is the original API response. It still holds placeholders, so it is safe
  to log.
- Pass `vault=Vault()` to keep placeholders consistent across turns.

It works with any client that has the OpenAI `chat.completions.create` interface,
including Azure OpenAI and local servers such as Ollama and vLLM.

For streaming, see [Streaming](streaming.md). To protect an app without touching
its code, see [Proxy server](proxy.md).
