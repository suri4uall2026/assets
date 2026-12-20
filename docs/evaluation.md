# Evaluation

The repository includes a synthetic, labelled eval set (English and Hinglish
templates, with hard negatives such as order and ticket numbers) and a scorer.

```bash
cd indic-pii-guard
python evals/generate.py && python evals/score.py --markdown
```

On the current set, the rule layer scores 1.000 precision and recall across all
13 types (1,372 labelled entities in 1,200 samples).

!!! warning "Read this honestly"
    The templates were written alongside the rules, so this is a regression test,
    not a real-world accuracy figure. The first run scored 0.991 and exposed two
    real bugs (a card number read as Aadhaar, and account numbers that pass
    checksums). Both are fixed and covered by tests.

A benchmark on messy real-world text (support tickets, chats, OCR) is the top item
on the roadmap. Help is welcome on
[issue #6](https://github.com/suri4uall2026/assets/issues/6).
