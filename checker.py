"""A conservative claim checker for short English support policies."""

import argparse
import json
import re
from decimal import Decimal
from pathlib import Path


def claims(text):
    """Keep decimals and noun lists intact. Split common independent clauses."""
    verb = r"\b(?:is|are|can|must|will|may|do|does|costs?|takes?|ships?|offers?|gets?)\b"
    parts = []
    for sentence in re.split(r"[;\n]+|[.!?]+(?=\s|$)", text):
        start = 0
        for join in re.finditer(r",?\s+(?:and|but|however)\s+", sentence, re.I):
            left = sentence[start:join.start()]
            right = sentence[join.end():]
            if re.search(verb, left, re.I) and re.match(r"(?:\w+\s+){1,4}" + verb, right, re.I):
                parts.append(left.strip())
                start = join.end()
        if sentence[start:].strip():
            parts.append(sentence[start:].strip())
    return parts


def normalize(text):
    text = text.casefold().replace("’", "'")
    for short, full in {"can't": "can not", "cannot": "can not",
                        "won't": "will not", "n't": " not",
                        "at no cost": "free"}.items():
        text = text.replace(short, full)
    # Preserve word order, quantities, currencies and qualifiers.
    tokens = re.findall(r"\d+(?:[.,]\d+)*|\w+|[^\w\s]", text)
    return tuple(word for word in tokens if word not in {"a", "an", "the"})


def conflict(left, right):
    """Only call a conflict when the rest of the statement aligns."""
    if left.count("not") + right.count("not") == 1:
        if tuple(w for w in left if w != "not") == tuple(w for w in right if w != "not"):
            return "opposite negation"
    if len(left) == len(right):
        changes = [(a, b) for a, b in zip(left, right) if a != b]
        if len(changes) == 1:
            a, b = changes[0]
            if {a, b} in ({"allowed", "prohibited"}, {"free", "paid"},
                          {"required", "optional"}, {"open", "closed"}):
                return "opposite terms"
            number = r"\d+(?:\.\d+)?"
            if (re.fullmatch(number, a) and re.fullmatch(number, b)
                    and Decimal(a) != Decimal(b)):
                return "different number"
    return None


def check(reference, answer, required=()):
    """Return one verdict per claim and any uncovered required policy facts."""
    policy = {normalize(line): line for line in claims(reference)}
    if not policy:
        raise ValueError("Provide a non-empty policy.")
    results = []
    covered = set()
    for claim in claims(answer):
        key = normalize(claim)
        verdict, evidence, reason = "unsupported", None, "no matching policy statement"
        if key in policy:
            verdict, evidence, reason = "supported", policy[key], "normalized match"
            covered.add(key)
        else:
            for fact, line in policy.items():
                difference = conflict(key, fact)
                if difference:
                    verdict, evidence, reason = "contradicted", line, difference
                    break
        results.append(dict(claim=claim, verdict=verdict, evidence=evidence, reason=reason))

    missing = []
    for line in required:
        parts = claims(line)
        if len(parts) != 1 or normalize(parts[0]) not in policy:
            raise ValueError(f"Required fact must be one policy statement: {line}")
        key = normalize(parts[0])
        if key not in covered:
            missing.append(policy[key])
    return {"claims": results, "missing": missing}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", help="Policy text")
    parser.add_argument("--answer", help="Customer-facing answer")
    parser.add_argument("--require", action="append", default=[], help="Required policy sentence")
    args = parser.parse_args()
    try:
        if args.reference is None and args.answer is None and not args.require:
            examples = json.loads(Path(__file__).with_name("examples.json").read_text(encoding="utf-8"))
            for case in examples["cases"]:
                print(f"\n{case['name']}")
                report = check(examples["reference"], case["answer"], case.get("required", []))
                for item in report["claims"]:
                    print(f"  {item['verdict']:14} {item['claim']}")
                    if item["evidence"]:
                        print(f"    Policy: {item['evidence']}")
                for fact in report["missing"]:
                    print(f"  missing        {fact}")
        elif args.reference is None or args.answer is None:
            parser.error("Pass both --reference and --answer, or neither for the demo.")
        else:
            print(json.dumps(check(args.reference, args.answer, args.require), indent=2))
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
