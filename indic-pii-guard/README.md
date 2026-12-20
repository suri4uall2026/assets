# indic-pii-guard

**Mask Indian personal data before it reaches an LLM, and restore it after.**

[![PyPI](https://img.shields.io/pypi/v/indic-pii-guard)](https://pypi.org/p/indic-pii-guard) [![CI](https://github.com/suri4uall2026/assets/actions/workflows/indic-pii-guard.yml/badge.svg)](https://github.com/suri4uall2026/assets/actions/workflows/indic-pii-guard.yml) [![License: MIT](https://img.shields.io/badge/license-MIT-blue) [![Docs](https://img.shields.io/badge/docs-online-indigo)](https://suri4uall2026.github.io/assets/)](https://github.com/suri4uall2026/assets/blob/main/indic-pii-guard/LICENSE)

![indic-pii-guard demo](https://raw.githubusercontent.com/suri4uall2026/assets/main/indic-pii-guard/docs/demo.gif)

Global PII tools miss Aadhaar, PAN, GSTIN, UPI IDs and Indian phone formats, and
they struggle with Hinglish. `indic-pii-guard` catches them with checksum-backed
rules that run fully offline, then swaps each value for a placeholder like
`<AADHAAR_1>`. The model never sees the real value, and your app puts it back
in the reply.

```text
Input : Mera PAN ABCPE1234F hai, call 98765 43210 or pay ravi@okicici.
Sent  : Mera PAN <PAN_1> hai, call <PHONE_1> or pay <UPI_ID_1>.
Reply : Done, I noted <PAN_1> ...   ->   Done, I noted ABCPE1234F ...
```

Also available for JavaScript/TypeScript: [indic-pii-guard-js](https://github.com/suri4uall2026/assets/tree/main/indic-pii-guard-js).

Built for teams in India adopting LLMs under the Digital Personal Data
Protection (DPDP) Act, 2023.

## Install

```bash
pip install indic-pii-guard            # rules only, zero dependencies
pip install "indic-pii-guard[llm]"     # + optional LLM layer for names/addresses
pip install "indic-pii-guard[proxy]"   # + drop-in proxy server
pip install "indic-pii-guard[langchain]"  # + LangChain wrapper
pip install "indic-pii-guard[llamaindex]" # + LlamaIndex wrapper
```

## Quick start

```python
from indic_pii_guard import PIIGuard

guard = PIIGuard()
result = guard.mask("Aadhaar 4914 1777 6311, PAN ABCPE1234F, mobile +91 98765 43210")

result.text
# 'Aadhaar <AADHAAR_1>, PAN <PAN_1>, mobile <PHONE_1>'

guard.unmask("Verified <PAN_1>.", result.vault)
# 'Verified ABCPE1234F.'
```

### With OpenAI

```python
from openai import OpenAI
from indic_pii_guard import PIIGuard, guarded_chat

reply, vault, raw = guarded_chat(
    OpenAI(),
    PIIGuard(),
    [{"role": "user", "content": "My PAN is ABCPE1234F, draft a note to my CA."}],
    model="<your model>",
)
# reply: PII restored for your user. raw: still placeholders, safe to log.
```

### Streaming replies

A streamed reply can split a placeholder across chunks (`<PA` + `N_1>`).
`guarded_chat_stream` buffers just enough to restore it, and never shows
half a placeholder to your user:

```python
from indic_pii_guard import guarded_chat_stream

for text in guarded_chat_stream(OpenAI(), PIIGuard(), messages, model="<your model>"):
    print(text, end="", flush=True)
```

For other streaming APIs, use `StreamUnmasker(vault).feed(chunk)` directly.

Reuse one `Vault` across a conversation so the same person or number always
maps to the same placeholder, even when it is written differently
(`9876543210` and `+91 98765 43210` both become `<PHONE_1>`).

### LangChain

Wrap any chat model or chain. Inputs are masked (strings, messages, prompt
values, or a dict of chain inputs) and outputs are unmasked, including
tool-call arguments and streamed chunks:

```python
from langchain_openai import ChatOpenAI
from indic_pii_guard.langchain import with_pii_guard

chain = with_pii_guard(prompt | ChatOpenAI(model="<your model>") | StrOutputParser())
chain.invoke({"ticket": "Refund nahi aaya. PAN ABCPE1234F, call +91 98765 43210."})
```

`invoke`, `ainvoke`, `stream` and `astream` all work. Pass `vault=Vault()` to
keep placeholders consistent across a conversation.

### LlamaIndex

```python
from llama_index.llms.openai import OpenAI
from indic_pii_guard.llamaindex import PIIGuardLLM

llm = PIIGuardLLM(OpenAI(model="<your model>"))
index.as_query_engine(llm=llm)  # or Settings.llm = llm
```

Prompts and chat messages are masked, replies unmasked. `complete`, `chat`,
their streaming and async versions all work.

### Zero-code: run it as a proxy

Already have an app that calls OpenAI? Run the proxy and change one line:

```bash
pip install "indic-pii-guard[proxy]"
indic-pii-guard serve --port 8787
```

```python
client = OpenAI(base_url="http://localhost:8787/v1")  # everything else stays the same
```

Every chat request is masked before it leaves, and every reply (streamed or
not, including tool-call arguments) is unmasked on the way back. It works with
any OpenAI-compatible SDK or language.

- **No stored credentials.** Your app's own API key is passed through to the
  upstream; the proxy keeps nothing.
- **Nothing retained.** Each request gets a fresh vault, and request and reply
  text is never logged.
- **Any upstream.** `--upstream https://your-azure-or-vllm-endpoint/v1`.
- The response header `x-pii-guard-masked` tells you how many values were masked.
- It binds to `127.0.0.1` by default. Keep it on a private network.

Or run it with Docker, no Python needed:

```bash
docker run --rm -p 127.0.0.1:8787:8787 ghcr.io/suri4uall2026/indic-pii-guard
```

### Block PII in commits and CI

`indic-pii-guard check` fails if files contain Indian PII. Output shows only the
type, location and last 4 characters, so CI logs don't leak what they report.

```yaml
# .pre-commit-config.yaml
repos:
  - repo: local
    hooks:
      - id: indic-pii-guard
        name: Block Indian PII (Aadhaar, PAN, UPI, ...)
        entry: indic-pii-guard check
        language: python
        additional_dependencies: ["indic-pii-guard==0.7.0"]
        types: [text]
```

Add `pii-guard: ignore` to a line to allow it on purpose. Emails are skipped by
default because they are everywhere in code; pass `--types` to choose types.

### Command line

```bash
cat ticket.txt | indic-pii-guard mask
indic-pii-guard scan ticket.txt            # JSON list of entities
indic-pii-guard mask --redact --types AADHAAR,PAN ticket.txt
indic-pii-guard check $(git ls-files)       # exit 1 if any file contains PII
```

## What it detects

| Entity | How it is confirmed |
|---|---|
| `AADHAAR` | 12 digits, first digit 2-9, **Verhoeff checksum** |
| `PAN` | Format plus holder-type character (P, C, H, F, T, ...) |
| `GSTIN` | State code, embedded PAN, **mod-36 checksum** |
| `CARD` | 13 to 19 digits, **Luhn checksum** |
| `PHONE` | Indian mobile, with or without +91 / 0, spaced or not, even glued to Indic script |
| `EMAIL`, `UPI_ID` | UPI handles are told apart from emails (`name@okicici` vs `name@mail.com`) |
| `IFSC` | Bank code + `0` + branch code |
| `BANK_ACCOUNT` | 9 to 18 digits **near "A/c", "account" (also खाता, ఖాతా)** |
| `VEHICLE_REG` | Valid state/UT code, plus BH series |
| `VOTER_ID` | EPIC format |
| `PASSPORT` | Indian format **near "passport"** |
| `PIN_CODE` | 6 digits **after "PIN" (also पिन कोड, పిన్ కోడ్, பின் கோடு) or a place name** (`Hyderabad - 500072`) |
| `ABHA` | 14-digit health ID: the printed `91-XXXX-XXXX-XXXX` layout, or any spacing **near "ABHA" / "health ID" / आभा** |
| `UAN` | 12-digit EPFO number **near "UAN", "PF", "EPF"**; `UAN: ...` outranks the Aadhaar checksum |
| `DRIVING_LICENCE` | State code + RTO + issue year (1950 to now) + 7-digit serial, e.g. `MH-1420110062821` |
| `PERSON`, `ADDRESS`, `DATE_OF_BIRTH` | Optional LLM layer (below) |

Checksums keep false positives low. A random 12-digit order number fails the
Aadhaar check about 90% of the time, and context words decide ambiguous
numbers: `A/c no 2202...` is an account even if it happens to pass Verhoeff.

## How the AI layer works

Names and addresses have no checksum, so they need a model. The design keeps
exposure to a minimum:

```text
text ──> [1] rule layer (offline) ──> <AADHAAR_1>, <PAN_1> ...
                                          │
                                          v
         [2] LLM layer (optional) ──> sees only rule-masked text
                                      returns names / addresses as JSON
                                          │
                                          v
         [3] exact-match check ──> drops anything the model invented
                                          │
                                          v
                              masked text + Vault (kept in memory)
```

```python
from openai import OpenAI
from indic_pii_guard import PIIGuard
from indic_pii_guard.llm import LLMDetector

# Any OpenAI-compatible endpoint works. A local model keeps names on your machine:
local = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
guard = PIIGuard(llm=LLMDetector(client=local, model="llama3.1"))

guard.mask("Ramesh Reddy, H.No 8-2-293, Banjara Hills. Aadhaar 4914 1777 6311.").text
# '<PERSON_1>, <ADDRESS_1>. Aadhaar <AADHAAR_1>.'
```

The prompt handles English, Hindi, Telugu, Tamil and romanised mixes. It is
in [`llm.py`](https://github.com/suri4uall2026/assets/blob/main/indic-pii-guard/src/indic_pii_guard/llm.py).

## Evaluation

`evals/` holds a synthetic, labelled set (English, Hinglish, Hindi and Telugu
templates, with
hard negatives such as order and ticket numbers) and a scorer.

```bash
python evals/generate.py && python evals/score.py --markdown
```

Rule layer on 1200 synthetic samples (exact span and type match):

| Entity | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| AADHAAR | 100 | 1.000 | 1.000 | 1.000 |
| ABHA | 109 | 1.000 | 1.000 | 1.000 |
| BANK_ACCOUNT | 110 | 1.000 | 1.000 | 1.000 |
| CARD | 30 | 1.000 | 1.000 | 1.000 |
| DRIVING_LICENCE | 50 | 1.000 | 1.000 | 1.000 |
| EMAIL | 67 | 1.000 | 1.000 | 1.000 |
| GSTIN | 67 | 1.000 | 1.000 | 1.000 |
| IFSC | 110 | 1.000 | 1.000 | 1.000 |
| PAN | 99 | 1.000 | 1.000 | 1.000 |
| PASSPORT | 27 | 1.000 | 1.000 | 1.000 |
| PHONE | 180 | 1.000 | 1.000 | 1.000 |
| PIN_CODE | 109 | 1.000 | 1.000 | 1.000 |
| UAN | 54 | 1.000 | 1.000 | 1.000 |
| UPI_ID | 116 | 1.000 | 1.000 | 1.000 |
| VEHICLE_REG | 55 | 1.000 | 1.000 | 1.000 |
| VOTER_ID | 28 | 1.000 | 1.000 | 1.000 |
| **Overall** | 1311 | 1.000 | 1.000 | 1.000 |

**Read this honestly:** the templates were written alongside the rules, so
this is a regression test, not a real-world accuracy figure. The first run
scored 0.991 and exposed two real bugs (a card number read as Aadhaar, and
account numbers that pass checksums); both are fixed and covered by tests.

### Messy text benchmark (synthetic)

Run the same exact-span scorer separately on support threads, mixed-script
chats and simulated OCR forms. From `indic-pii-guard/`:

```bash
out=$(mktemp -d)
python evals/benchmark.py "$out" --seed 2026 --repeats 20
for group in tickets chats ocr; do
  echo "$group"
  python evals/score.py --data "$out/$group.jsonl" --markdown
done
```

Each file has five handwritten templates (one negative-only), repeated with
fresh synthetic values. The generator writes `text` and `labels` as JSONL;
`start` is inclusive and `end` exclusive in Python Unicode code points.
Labels cover the inserted identifiers only, not adjacent script, punctuation,
order numbers or ticket references. No customer messages or scans are used.

Rule layer with seed 2026 and 20 repeats (100 samples per group):

| Group | Gold spans | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| Tickets | 140 | 1.000 | 1.000 | 1.000 |
| Chats | 100 | 1.000 | 0.600 | 0.750 |
| OCR | 140 | 1.000 | 0.714 | 0.833 |

The chat run missed phone numbers touching Telugu text and PIN codes in a
Tamil exchange. The OCR run missed account and passport numbers with noisy
field labels. Repeats vary identifiers, not wording. OCR noise affects headings
and layout, not identifier characters. These are stress tests, not estimates
of production accuracy. New, independently written contexts are welcome.

**Update (0.7.0):** the fixes for these misses, tracked in
[issue #12](https://github.com/suri4uall2026/assets/issues/12), bring all three
groups to 1.000 (chats from 0.600, OCR from 0.714). Those fixes were written
against these templates, so treat 1.000 as "the known cases are handled", not
as production accuracy. CI reruns this benchmark on every change and shows the
current scores in each run's summary.

### Real-world style benchmark

`evals/realworld/` holds 34 hand-written samples that look like real support
tickets, WhatsApp chats, OCR'd forms, call transcripts, logs and config files,
including formats the rules were not originally designed for. All identifier
values are still randomly generated.

```bash
python evals/realworld/build.py && python evals/realworld/score.py --markdown --details
```

| Entity | Gold | Caught | Missed | Partial leaks | False positives |
|---|---:|---:|---:|---:|---:|
| AADHAAR | 6 | 6 | 0 | 0 | 0 |
| BANK_ACCOUNT | 2 | 2 | 0 | 0 | 0 |
| CARD | 2 | 2 | 0 | 0 | 0 |
| EMAIL | 2 | 2 | 0 | 0 | 0 |
| GSTIN | 1 | 1 | 0 | 0 | 0 |
| IFSC | 1 | 1 | 0 | 0 | 0 |
| PAN | 5 | 5 | 0 | 0 | 1 |
| PASSPORT | 1 | 1 | 0 | 0 | 0 |
| PHONE | 9 | 8 | 1 | 0 | 0 |
| PIN_CODE | 2 | 1 | 1 | 0 | 0 |
| UPI_ID | 3 | 3 | 0 | 0 | 0 |
| VEHICLE_REG | 1 | 1 | 0 | 0 | 0 |
| VOTER_ID | 1 | 1 | 0 | 0 | 0 |
| **Total** | 36 | 34 | 2 | 0 | 1 |

**Recall 94%, precision 97%, no partial leaks.** The first run scored 81% recall
and led to support for dotted and line-broken Aadhaar numbers (OCR), spaced PAN,
`(+91)` phone numbers, lowercase number plates and space-grouped account numbers.

Known gaps, kept in the benchmark on purpose:

- **Landline numbers** (`040-2345 6789`) are not detected yet.
- **PIN codes without a separator** (`Hyderabad 500081`) are not detected, to
  avoid flagging every 6-digit number.
- **PAN-shaped product codes** (`XYZTP4567K`) are flagged as PAN. PAN has no checksum.
- **Devanagari digits** (`९८७६५४३२१०`) are not detected yet.

This set is small and was written by one person, so treat it as an honest
sanity check, not a definitive accuracy figure. More samples are welcome in
[issue #6](https://github.com/suri4uall2026/assets/issues/6).

## Privacy and security

- **No credentials in this repo.** Keys go in a local `.env` (see
  [`.env.example`](https://github.com/suri4uall2026/assets/blob/main/indic-pii-guard/.env.example)); CI runs a gitleaks secret scan.
- **No real personal data.** Every identifier in tests and evals comes from
  [`synthetic.py`](https://github.com/suri4uall2026/assets/blob/main/indic-pii-guard/src/indic_pii_guard/synthetic.py), which generates random
  values with valid checksums.
- The `Vault` holds original values in memory. Don't log or persist it.
- This library reduces exposure. It is not legal advice and does not make an
  application DPDP-compliant by itself.

See [SECURITY.md](https://github.com/suri4uall2026/assets/blob/main/indic-pii-guard/SECURITY.md) to report a bypass privately.

## Roadmap

- [x] Real-world style benchmark v1 (0.6.0); more samples welcome
- [ ] Landline numbers and Devanagari digits
- [ ] LLM-layer evals in Hindi, Telugu, Tamil scripts
- [ ] PHP / Laravel package with the same API
- [ ] More IDs: ABHA, UAN, driving licence, ration card
- [x] Streaming unmask for token-by-token responses (0.2.0)
- [x] Proxy that guards any OpenAI-compatible endpoint (0.3.0)
- [x] LangChain integration (0.4.0)
- [x] JavaScript/TypeScript package (indic-pii-guard-js)
- [x] LlamaIndex integration (0.5.0)

## Contributing

See [CONTRIBUTING.md](https://github.com/suri4uall2026/assets/blob/main/indic-pii-guard/CONTRIBUTING.md). Good first issues: new identifiers,
hard negatives, and templates in more languages.

## License

MIT © 2026 Suresh Grandhi
