"""Use a local model (Ollama) for the name/address layer, so nothing leaves your machine.

    ollama pull llama3.1
    pip install "indic-pii-guard[llm]"
    python examples/local_llm_names.py
"""

from openai import OpenAI

from indic_pii_guard import PIIGuard
from indic_pii_guard.llm import LLMDetector

# Ollama serves an OpenAI-compatible API. The key is a dummy value it ignores.
local = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")

guard = PIIGuard(llm=LLMDetector(client=local, model="llama3.1"))

text = "Ramesh Reddy, H.No 8-2-293, Road No 12, Banjara Hills. Aadhaar 4914 1777 6311."
result = guard.mask(text)

print(result.text)
# e.g. <PERSON_1>, <ADDRESS_1>. Aadhaar <AADHAAR_1>.
print(guard.unmask(result.text, result.vault) == text)
