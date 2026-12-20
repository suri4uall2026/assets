# Privacy and security

## What leaves your machine

| Component | Sends text anywhere? |
|---|---|
| Rule layer (`PIIGuard`, `detect`) | No. Fully offline. |
| AI layer | Only rule-masked text, and only to the endpoint you choose. Use a local model to keep everything in-house. |
| Proxy | Masked requests to your chosen upstream. Stores and logs nothing. |

## The vault

The vault holds the original values in memory so replies can be unmasked. Keep it
for the length of a request or conversation, and don't log it or persist it
unencrypted.

## Limits

- This reduces the personal data you send to an LLM. It is not legal advice and
  does not make an application DPDP-compliant by itself.
- Detection is not perfect. Free-text identifiers and unusual formats can slip
  through, especially without the AI layer.

## Reporting a bypass

Found a way for real PII to slip past the detectors? Please report it privately:
**Security tab > Report a vulnerability** on the
[GitHub repository](https://github.com/suri4uall2026/assets/security).

## Supply chain

Both packages are published from GitHub Actions through **trusted publishing**:
no API tokens are stored anywhere, and each release carries signed provenance.
Every identifier in the tests and evals is randomly generated.
