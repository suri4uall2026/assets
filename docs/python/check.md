# Block PII in commits and CI

`indic-pii-guard check` scans files and exits with code 1 if any contain Indian
PII. Use it to stop real Aadhaar, PAN, card or account numbers from being
committed in test data, fixtures, logs or notebooks.

```bash
indic-pii-guard check $(git ls-files)
```

```text
tests/fixtures/users.json:14:22: AADHAAR ...6311
notebooks/analysis.ipynb:88:10: PAN ...234F

indic-pii-guard: found 2 possible PII value(s). ...
```

The output shows only the type, location and **last 4 characters**, so CI logs
don't leak the values they report.

## pre-commit

```yaml
# .pre-commit-config.yaml
repos:
  - repo: local
    hooks:
      - id: indic-pii-guard
        name: Block Indian PII (Aadhaar, PAN, UPI, ...)
        entry: indic-pii-guard check
        language: python
        additional_dependencies: ["indic-pii-guard==0.6.0"]
        types: [text]
```

## GitHub Actions

```yaml
- uses: actions/setup-python@v6
  with: { python-version: "3.12" }
- run: pip install indic-pii-guard && indic-pii-guard check $(git ls-files)
```

## Allowing a line on purpose

Add `pii-guard: ignore` anywhere on the line, for example in a comment:

```python
EXAMPLE_PAN = "ABCPE1234F"  # pii-guard: ignore (documentation example)
```

## Choosing types

Emails are skipped by default because they appear everywhere in code (authors,
package metadata). Choose exactly what to check with `--types`:

```bash
indic-pii-guard check --types AADHAAR,PAN,CARD,BANK_ACCOUNT $(git ls-files)
```

Binary files and files over 2 MB are skipped.
