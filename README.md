# Tiny policy checker

Uses only the Python standard library.

## Run all examples

From this folder, run:

```sh
python checker.py
```

This loads `policy.txt` and every case in `examples.json`, prints each claim's verdict, and exits with a nonzero status if an expected overall verdict fails. `python checker.py --examples` does the same thing.

To check one answer instead:

```sh
python checker.py policy.txt "Shipping fees are refundable."
```

## What it checks

- Splits answers at sentence punctuation and then at `and` / `but`.
- Marks each claim `supported`, `unsupported`, `contradicts`, or `off topic` using token overlap, numeric and negation checks, and a few explicit conflicts for this policy.
- Reports required policy facts that appear to be missing. The required facts are listed in `checker.py`.
- Aggregates claims as `supported`, `unsupported`, or `in between`.

## Limits and next step

This is a deterministic demo, not semantic fact checking. It can reject paraphrases, miss implied rules, and be fooled by word overlap, negation scope, or conjunction splitting. Contradiction and omission checks are hand-written for this one policy and can miss equivalent wording. A concrete next change would be to represent policy rules as structured fields (subject, action, condition, number, polarity) and compare claims against those fields.
