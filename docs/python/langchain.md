# LangChain

```bash
pip install "indic-pii-guard[langchain]"
```

Wrap any chat model or chain:

```python
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from indic_pii_guard.langchain import with_pii_guard

prompt = ChatPromptTemplate.from_messages([("human", "Customer says: {ticket}")])
chain = with_pii_guard(prompt | ChatOpenAI(model="<your model>") | StrOutputParser())

chain.invoke({"ticket": "Refund nahi aaya. PAN ABCPE1234F, call +91 98765 43210."})
```

- **Inputs masked:** strings, messages (including multi-part), prompt values, and
  dicts of chain inputs.
- **Outputs unmasked:** message text, tool-call arguments, strings and dicts.
- `invoke`, `ainvoke`, `stream` and `astream` all work. Streamed chunks never show
  half a placeholder.
- Pass `vault=Vault()` to keep placeholders consistent across a conversation.
