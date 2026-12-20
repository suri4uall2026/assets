# Contributing

Thanks for helping make LLMs safer to use with Indian data.

## Setup

```bash
git clone https://github.com/suri4uall2026/assets
cd assets/indic-pii-guard
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
ruff check . && ruff format --check .
```

## Good first contributions

- A new identifier (ABHA health ID, UAN, driving licence, ration card): add a
  validator in `validators.py`, a `Rule` in `rules.py`, a generator in
  `synthetic.py`, and tests.
- Hard negatives: real-world look-alikes (order IDs, invoice numbers) that the
  detectors wrongly flag. Add them to `evals/generate.py` templates.
- Templates in more languages and scripts for the eval set.
- Better prompts for the LLM layer, with before/after numbers.

## Rules

1. **Never commit real personal data.** Use `indic_pii_guard.synthetic` or
   obviously fake values.
2. **Never commit credentials.** Keys belong in a local `.env` (see
   `.env.example`). CI runs a secret scan on every pull request.
3. Every new detector needs tests for matches *and* for near-misses.
4. Re-run `python evals/score.py --markdown` and update the README table if
   numbers change.

## Releasing (maintainers)

1. Bump `version` in `pyproject.toml` and `__version__` in `src/indic_pii_guard/__init__.py`.
2. Move the CHANGELOG entry out of "unreleased".
3. Tag and push: `git tag indic-pii-guard-v0.1.1 && git push origin indic-pii-guard-v0.1.1`

The `indic-pii-guard release` workflow tests, builds and publishes to PyPI
through Trusted Publishing. No PyPI token is stored in the repo.

## Code of conduct

Be respectful and constructive. This project follows the
[Contributor Covenant 2.1](https://www.contributor-covenant.org/version/2/1/code_of_conduct/).
Report problems through GitHub's private security reporting.
