"""Protect a LangChain chat model or chain.

pip install "indic-pii-guard[langchain]" langchain-openai
export OPENAI_API_KEY=...            # never commit this
export INDIC_PII_GUARD_MODEL=<model name>
python examples/langchain_chat.py
"""

import os

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from indic_pii_guard.langchain import with_pii_guard

llm = ChatOpenAI(model=os.environ["INDIC_PII_GUARD_MODEL"])
prompt = ChatPromptTemplate.from_messages(
    [("system", "You are a support agent. Reply in one short paragraph."), ("human", "{ticket}")]
)

chain = with_pii_guard(prompt | llm | StrOutputParser())

ticket = "Refund nahi aaya. PAN ABCPE1234F, call me on +91 98765 43210."
for text in chain.stream({"ticket": ticket}):
    print(text, end="", flush=True)
print()
