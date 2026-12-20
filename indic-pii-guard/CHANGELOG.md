# Changelog

## 0.8.0 (2026-12-20)

- New detectors (#1, #2, #3):
  - `ABHA` health ID: the printed `91-XXXX-XXXX-XXXX` layout on its own, other
    spacing near "ABHA", "health ID", आभा or ఆభా.
  - `UAN` (EPFO): 12 digits near "UAN", "PF", "EPF" or "universal account".
    `UAN: ...` outranks the Aadhaar checksum, like `A/c no` does.
  - `DRIVING_LICENCE`: state code, RTO, plausible issue year and 7-digit serial.
- Bank accounts near खाता / ఖాతా (Hindi and Telugu for "account").
- Eval set now includes Devanagari and Telugu script templates (#4).

## 0.7.0 (2026-12-20)

- Phone numbers glued to Indic script are detected (`9876543210కి`,
  `फोन9876543210`); digits glued to Latin letters (`ID9876543210`) still are not.
- PIN codes with a native-script "PIN code" nearby (पिन कोड, పిన్ కోడ్, பின் கோடு).
- Noisy OCR labels: `A / C  N0` for accounts, `Passp0rt` for passports.
- Found by the messy-text benchmark contributed in #7; closes #12.

## 0.6.1 (2026-12-20)

- Fix: on Python 3.9 to 3.11, options placed between file names
  (`indic-pii-guard check --types PAN file.txt`) were rejected. Found by CI.

## 0.6.0 (2026-12-20)

- `indic-pii-guard check FILE...`: fail if files contain Indian PII, for
  pre-commit hooks and CI. Reports type, location and last 4 characters only.
  `pii-guard: ignore` silences a line.
- Docker image for the proxy: `ghcr.io/suri4uall2026/indic-pii-guard`.
- Real-world style benchmark (`evals/realworld/`): 34 hand-written samples.
- Better detection of messy formats found by the benchmark: Aadhaar with dots or
  an OCR line break, PAN with OCR spaces, `(+91)` phone numbers, lowercase number
  plates, space-grouped account numbers, and "acc no." as account context.
  Real-world recall went from 81% to 94%.

## 0.5.0 (2026-12-20)

- LlamaIndex integration: `PIIGuardLLM(llm)` masks prompts and chat messages
  and unmasks replies, including streaming and async. Works anywhere LlamaIndex
  takes an LLM (query engines, `Settings.llm`). Install with
  `pip install "indic-pii-guard[llamaindex]"`.

## 0.4.0 (2026-12-20)

- LangChain integration: `with_pii_guard(model_or_chain)` masks inputs and
  unmasks outputs, tool-call arguments and streamed chunks. Supports `invoke`,
  `ainvoke`, `stream`, `astream`. Install with `pip install "indic-pii-guard[langchain]"`.

## 0.3.0 (2026-12-20)

- Drop-in proxy: `indic-pii-guard serve` runs an OpenAI-compatible server that
  masks chat requests and unmasks replies, including streaming and tool-call
  arguments. Pass-through auth, no stored credentials, no content logging.
  Install with `pip install "indic-pii-guard[proxy]"`.

## 0.2.0 (2026-12-20)

- Streaming support: `StreamUnmasker` and `guarded_chat_stream()` restore
  placeholders that arrive split across chunks, and never emit half a placeholder.
- README demo GIF and badges.

## 0.1.0 (2026-12-20)

- Rule layer for 13 entity types: Aadhaar (Verhoeff), PAN, GSTIN (checksum),
  payment card (Luhn), phone, email, UPI ID, IFSC, bank account, vehicle
  registration (incl. BH series), voter ID, passport, PIN code.
- Reversible placeholders with a per-conversation `Vault`; `redact` mode.
- Optional LLM layer for names, addresses and dates of birth via any
  OpenAI-compatible endpoint. It only ever sees rule-masked text.
- `guarded_chat()` wrapper for the OpenAI Chat Completions API.
- `indic-pii-guard scan|mask` CLI.
- Synthetic eval set and scorer.
