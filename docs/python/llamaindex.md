# LlamaIndex

```bash
pip install "indic-pii-guard[llamaindex]"
```

Wrap any LlamaIndex LLM and use it wherever LlamaIndex takes one:

```python
from llama_index.core import Settings
from llama_index.llms.openai import OpenAI
from indic_pii_guard.llamaindex import PIIGuardLLM

llm = PIIGuardLLM(OpenAI(model="<your model>"))

index.as_query_engine(llm=llm)   # one query engine
Settings.llm = llm               # or everywhere
```

- Prompts and every text block in chat messages are masked; replies are unmasked.
- `complete`, `chat`, their streaming versions and their async versions all work.
- Pass `vault=Vault()` to keep placeholders consistent across a conversation.

!!! note
    Your documents are sent to the embedding model separately from the LLM. This
    wrapper protects LLM calls. If your documents contain PII, mask them before
    indexing too.
