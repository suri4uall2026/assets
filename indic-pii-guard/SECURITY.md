# Security Policy

## Reporting a vulnerability

Please do not open a public issue for security problems, such as a way to make
real PII slip past the detectors.

Use GitHub's private reporting instead: **Security tab > Report a vulnerability**
on this repository. You will get a reply within 7 days.

## Scope and limits

- indic-pii-guard reduces the PII sent to an LLM. It is not a guarantee, and it
  does not make an application DPDP-compliant on its own.
- The `Vault` holds the original values in memory. Do not log it or persist it
  unencrypted.
- The optional LLM layer must read text to find names in it. Point it at a
  local model if that text must not leave your infrastructure.

## Test data

All identifiers in this repo are randomly generated (`indic_pii_guard.synthetic`).
Pull requests containing real Aadhaar, PAN, card or account numbers will be
closed and the history rewritten.
