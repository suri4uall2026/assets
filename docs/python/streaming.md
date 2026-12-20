# Streaming

A streamed reply can split a placeholder across chunks: `<PA` in one chunk and
`N_1>` in the next. Naive unmasking misses it, and your user briefly sees half a
placeholder. `indic-pii-guard` buffers just enough to restore it.

## With OpenAI

```python
from openai import OpenAI
from indic_pii_guard import PIIGuard, guarded_chat_stream

for text in guarded_chat_stream(OpenAI(), PIIGuard(), messages, model="<your model>"):
    print(text, end="", flush=True)
```

## With any other stream

```python
from indic_pii_guard import StreamUnmasker

unmasker = StreamUnmasker(vault)
for chunk in stream:
    print(unmasker.feed(chunk), end="")
print(unmasker.flush())
```

`feed` never returns a partial placeholder. Ordinary text containing `<` (such as
`a < b`) passes straight through.
