# Changelog

## 0.4.0 (2026-12-20)

Same detection changes as the Python package 0.8.0, with parity checked on
1,417 samples:

- New detectors: `ABHA` (health ID), `UAN` (EPFO), `DRIVING_LICENCE`.
- Bank accounts near खाता / ఖాతా.
- Parity fixtures are now rebuilt by `scripts/make_fixtures.py`.

## 0.3.0 (2026-12-20)

Same detection changes as the Python package 0.7.0, with parity checked on
1,394 samples:

- Phone numbers glued to Indic script are detected (`9876543210కి`,
  `फोन9876543210`); digits glued to Latin letters (`ID9876543210`) still are not.
- PIN codes with a native-script "PIN code" nearby (पिन कोड, పిన్ కోడ్, பின் கோடு).
- Noisy OCR labels: `A / C  N0` for accounts, `Passp0rt` for passports.
- Found by the messy-text benchmark contributed in #7; closes #12.

## 0.2.0 (2026-12-20)

- Same detection improvements as the Python package 0.6.0: Aadhaar with dots or
  an OCR line break, PAN with OCR spaces, `(+91)` phone numbers, lowercase number
  plates, space-grouped account numbers. Parity now checked on 1,250+ samples,
  including the real-world style benchmark.

## 0.1.1 (2026-12-20)

- README badges. First release published through npm trusted publishing
  (no stored tokens), with signed provenance.

## 0.1.0 (2026-12-20)

- First release: JS/TS port of the indic-pii-guard rule layer (13 entity types,
  checksum-validated), reversible placeholders with `Vault`, redact mode,
  `StreamUnmasker`, and `guardedChat` / `guardedChatStream` for the OpenAI SDK.
- Detection parity with the Python package, verified on 1,200+ samples.
