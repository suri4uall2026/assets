# Changelog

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
