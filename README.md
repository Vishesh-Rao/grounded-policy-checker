# Grounded or not?

Check a short support answer against a written policy. Each claim gets its own verdict, so an invented benefit cannot hide behind a correct sentence.

## Run the five examples

From this folder, use Python 3.9+ with no extra packages or API keys.

```sh
python checker.py
```

If you use uv, run `uv run checker.py`. To run the tests, use `python -m unittest -v`.

## Check your own answer

```sh
python checker.py --reference "Helmets are free. Riders must bring a photo ID." --answer "Helmets are free and delivery is available." --require "Riders must bring a photo ID."
```

The command returns JSON. Here is how to read this example.

| Claim | Verdict | Evidence |
| --- | --- | --- |
| Helmets are free | supported | Helmets are free |
| delivery is available | unsupported | No matching policy statement |

The photo ID rule also appears in `missing`. Repeat `--require` for each mandatory policy sentence. Only supported claims count toward coverage. The caller decides which facts matter for the customer's question.

For longer inputs, import `check(reference, answer, required=())` from `checker.py` and pass strings plus an optional list of required sentences.

## How it works

1. Split both texts at sentence boundaries, line breaks, semicolons and some conjunctions with a verb on each side.
2. Normalize case, articles, common negative contractions and the phrase “at no cost”. Keep word order, units and conditions. A full normalized match is **supported**.
3. If the wording otherwise aligns, flag a changed number, added or removed “not”, or a small set of opposite terms as **contradicted**. For example, “Delivery takes 5 days” conflicts with “Delivery takes 3 days”.
4. Mark everything else **unsupported**. This means the checker could not establish support. It includes unrelated claims.

## Limits and next step

This works best with one complete rule per sentence. It misses paraphrases such as “No fee applies” for “It's free”. It can also misread a changed upper bound as a contradiction even when the answer gives a looser guarantee. A shared subject in “We ship and accept returns” can leave two claims together.

With more time I would build a small labeled set of paraphrases and near misses, then measure how often new matching rules accept an incorrect claim. I would start with time limits, exceptions and eligibility conditions.
