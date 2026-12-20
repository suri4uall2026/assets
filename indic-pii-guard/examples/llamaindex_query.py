"""Protect a LlamaIndex LLM, including inside a query engine.

pip install "indic-pii-guard[llamaindex]" llama-index-llms-openai
export OPENAI_API_KEY=...            # never commit this
export INDIC_PII_GUARD_MODEL=<model name>
python examples/llamaindex_query.py
"""

import os

from llama_index.core import PromptTemplate
from llama_index.llms.openai import OpenAI

from indic_pii_guard.llamaindex import PIIGuardLLM

llm = PIIGuardLLM(OpenAI(model=os.environ["INDIC_PII_GUARD_MODEL"]))

ticket = "Refund nahi aaya. PAN ABCPE1234F, call me on +91 98765 43210."
print(llm.predict(PromptTemplate("Summarise this support ticket in one line: {ticket}"), ticket=ticket))

# Anywhere LlamaIndex accepts an LLM, pass the wrapped one, e.g.:
#   index.as_query_engine(llm=llm)
#   Settings.llm = llm
