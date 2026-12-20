# Contributing

Thanks for helping make LLMs safer to use with Indian data.

## Good first contributions

Look for issues tagged
[good first issue](https://github.com/suri4uall2026/assets/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22):

- New detectors: ration card, landline numbers
- Tamil and Kannada script templates for the eval set; Devanagari digits
- Hard negatives: real-world look-alikes the detectors wrongly flag

Bigger items: the [PHP/Laravel port](https://github.com/suri4uall2026/assets/issues/5)
and the [real-world benchmark](https://github.com/suri4uall2026/assets/issues/6).

## Setup

=== "Python"

    ```bash
    git clone https://github.com/suri4uall2026/assets
    cd assets/indic-pii-guard
    python -m venv .venv && source .venv/bin/activate
    pip install -e ".[dev]"
    pytest && ruff check . && ruff format --check .
    ```

=== "JavaScript"

    ```bash
    cd assets/indic-pii-guard-js
    npm ci && npm test
    ```

## Rules

1. **Never commit real personal data.** Use `indic_pii_guard.synthetic` or obviously
   fake values.
2. **Never commit credentials.** CI runs a secret scan.
3. Every new detector needs tests for matches and for near-misses.
4. A detector change in Python must be mirrored in the JS port. The parity test
   will tell you if the two disagree.
