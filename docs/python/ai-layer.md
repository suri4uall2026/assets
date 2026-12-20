# Names and addresses (AI layer)

Names and addresses have no checksum, so finding them needs a model. The optional
AI layer asks any OpenAI-compatible model to find `PERSON`, `ADDRESS` and
`DATE_OF_BIRTH`.

```bash
pip install "indic-pii-guard[llm]"
```

```python
from openai import OpenAI
from indic_pii_guard import PIIGuard
from indic_pii_guard.llm import LLMDetector

# A local model keeps names on your machine:
local = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
guard = PIIGuard(llm=LLMDetector(client=local, model="llama3.1"))

guard.mask("Ramesh Reddy, H.No 8-2-293, Banjara Hills. Aadhaar 4914 1777 6311.").text
# '<PERSON_1>, <ADDRESS_1>. Aadhaar <AADHAAR_1>.'
```

## How it keeps exposure low

1. **The rule layer runs first.** Aadhaar, PAN, phone numbers and the other
   structured identifiers are placeholders before the model sees anything.
2. **It can run locally.** Point it at Ollama or vLLM, and the text never leaves
   your infrastructure.
3. **Hallucinations are dropped.** Anything the model reports that isn't actually
   in the text is ignored.

The prompt handles English, Hindi, Telugu, Tamil and romanised mixes. If you
don't pass a model name, it reads `INDIC_PII_GUARD_MODEL` from the environment.
