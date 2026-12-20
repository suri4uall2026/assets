# Evaluation

## Synthetic regression set

The repository includes a synthetic, labelled eval set (English, Hinglish,
Hindi and Telugu templates, with hard negatives such as order and ticket numbers) and a scorer.

```bash
cd indic-pii-guard
python evals/generate.py && python evals/score.py --markdown
```

On the current set, the rule layer scores 1.000 precision and recall across all
16 types (1,311 labelled entities in 1,200 samples).

!!! warning "Read this honestly"
    The templates were written alongside the rules, so this is a regression test,
    not a real-world accuracy figure. The first run scored 0.991 and exposed two
    real bugs (a card number read as Aadhaar, and account numbers that pass
    checksums). Both are fixed and covered by tests.

## Real-world style benchmark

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

## Messy text benchmark (synthetic)

Contributed by [@exitliqllm](https://github.com/exitliqllm) in
[PR #7](https://github.com/suri4uall2026/assets/pull/7). It scores three groups
separately, with templates written by hand and identifiers generated
synthetically: support threads, mixed-script chats (Hindi, Telugu, Tamil) and
simulated OCR forms.

```bash
cd indic-pii-guard
out=$(mktemp -d)
python evals/benchmark.py "$out" --seed 2026 --repeats 20
for group in tickets chats ocr; do
  python evals/score.py --data "$out/$group.jsonl" --markdown
done
```

Its first run found phone numbers touching Telugu text, PIN codes in a Tamil chat
and noisy OCR labels (`A / C  N0`, `Passp0rt`) that the rules missed: chats scored
0.600 recall and OCR 0.714. The fixes in 0.7.0
([issue #12](https://github.com/suri4uall2026/assets/issues/12)) bring all three
groups to 1.000. They were written against these templates, so read that as "the
known cases are handled", not as production accuracy. CI reruns it on every change
and shows the current scores in each run's summary.

