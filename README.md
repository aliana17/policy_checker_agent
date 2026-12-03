# Tiny policy checker

Run the three built-in examples with one command:

```sh
python checker.py
```

Or pass a policy file and a quoted answer:

```sh
python checker.py policy.txt "Customers may return unused items within 30 days of delivery for a refund to the original payment method."
```

The standard-library-only checker splits the answer at sentence punctuation, then splits each sentence at `and` and `but` to check the resulting claims individually against policy sentences. It removes a small set of common filler words, then requires at least 60% of a claim's remaining tokens to overlap one policy sentence. The claim's numeric values and presence of a negation word must also match that policy sentence. The result for each claim is `supported` or `unsupported`; the aggregate is `supported`, `unsupported`, or `in between` based on whether all, none, or some claims are supported.

## Mixed answer example

Input:

```text
Customers may return unused items within 30 days of delivery for a refund to the original payment method. Shipping fees are refunded too.
```

Sample output from the built-in example runner:

```text
PASS in between: in between (expected in between)
  [supported] Customers may return unused items within 30 days of delivery for a refund to the original payment method.
  [unsupported] Shipping fees are refunded too.
```

## Where it gets fooled

- A true paraphrase can be rejected because its important words differ from the policy wording.
- Token overlap does not understand roles or relationships. A claim that reuses policy words but swaps who must act, or changes a condition, may pass.
- The small negation list misses scope and equivalents such as “only,” “except,” and “unless.” One matching negation word is not proof that two sentences mean the same thing.
- Numeric matching catches changed digits, but not all equivalent or conflicting quantities (for example, “one month” versus “30 days”).
- Splitting at every `and` or `but` can break a single idea whose wording contains one of those words. The splitter is deliberately simple and does not parse grammar; abbreviations can also confuse sentence splitting.
- A rule implied by the policy is not checked as an implication; it must overlap a sentence directly.

## One concrete next architectural change

Represent each policy rule as a small structured record (subject, action, condition, number, polarity), then compare each extracted answer claim against those fields. This makes number, negation, and actor checks explicit and reviewable without adding a model or dependency. It still requires a human to write or verify the policy records.
