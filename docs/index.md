# indic-pii-guard

**Mask Indian personal data before it reaches an LLM, and restore it after.**

![indic-pii-guard demo](assets/demo.gif)

Global PII tools miss Aadhaar, PAN, GSTIN, UPI IDs and Indian phone formats, and
they struggle with Hinglish. `indic-pii-guard` catches them with checksum-backed
rules that run fully offline, then swaps each value for a placeholder like
`<AADHAAR_1>`. The model never sees the real value, and your app puts it back in
the reply.

```text
Input : Mera PAN ABCPE1234F hai, call 98765 43210 or pay ravi@okicici.
Sent  : Mera PAN <PAN_1> hai, call <PHONE_1> or pay <UPI_ID_1>.
Reply : Done, I noted <PAN_1> ...   ->   Done, I noted ABCPE1234F ...
```

=== "Python"

    ```bash
    pip install indic-pii-guard
    ```

=== "JavaScript / TypeScript"

    ```bash
    npm install indic-pii-guard
    ```

## Pick your path

| You want to... | Use |
|---|---|
| Mask text in your own code | [Masking basics](python/basics.md) or [JavaScript](javascript.md) |
| Protect OpenAI calls with one function | [With OpenAI](python/openai.md) |
| Protect an existing app **without code changes** | [Proxy server](python/proxy.md) |
| Protect a LangChain or LlamaIndex app | [LangChain](python/langchain.md), [LlamaIndex](python/llamaindex.md) |
| Also mask names and addresses | [AI layer](python/ai-layer.md) |
| Stop real IDs being committed to git | [Block PII in commits and CI](python/check.md) |

## Why checksums matter

An Aadhaar number is 12 digits, and so are order IDs, tracking numbers and most
reference numbers in a support inbox. A plain `\d{12}` regex masks all of them and
breaks the reply. `indic-pii-guard` verifies the Aadhaar **Verhoeff checksum**,
which a random 12-digit number passes only about 1 time in 10, plus the GSTIN
mod-36 checksum and the Luhn check for cards. See [What it detects](detectors.md).

Built for teams in India adopting LLMs under the Digital Personal Data Protection
(DPDP) Act, 2023. MIT licensed, and contributions are welcome.
