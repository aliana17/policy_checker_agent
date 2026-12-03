"""Tiny deterministic policy support checker; standard library only."""

import json
import re
import sys
from pathlib import Path


def split_claims(text: str) -> list[str]:
    """Split sentences, then common claim-joining conjunctions."""
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    claims = []
    for sentence in sentences:
        # Sentence punctuation separates top-level units; these conjunctions
        # commonly introduce another independently checkable clause.
        parts = re.split(r"\s+(?:and|but)\s+", sentence, flags=re.IGNORECASE)
        claims.extend(part.strip(" ,") for part in parts if part.strip(" ,"))
    return claims


STOP_WORDS = {"a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "is", "it", "may", "of", "on", "or", "the", "to", "with"}
NEGATIONS = {"not", "no", "never", "cannot", "can't", "isn't", "aren't", "won't", "without"}
REQUIRED_FACTS = [
    "Unused items may be returned within 30 days of delivery.",
    "Contact support with the order number to request a return.",
    "Refunds follow receipt and inspection of the returned item.",
    "Shipping fees are not refundable.",
    "Gift cards cannot be returned for cash.",
]


def tokens(text: str) -> set[str]:
    return set(re.findall(r"\b\w+\b", text.casefold())) - STOP_WORDS


def classify_claim(claim: str, policy_sentences: list[str]) -> str:
    """Classify one claim using overlap plus a few policy-specific conflicts."""
    conflict = contradiction(claim)
    if conflict:
        return conflict

    claim_tokens = tokens(claim)
    claim_numbers = set(re.findall(r"\b\d+(?:\.\d+)?\b", claim))
    claim_negation = bool(claim_tokens & NEGATIONS)
    for sentence in policy_sentences:
        policy_tokens = tokens(sentence)
        if not claim_tokens or not policy_tokens:
            continue
        overlap = len(claim_tokens & policy_tokens) / len(claim_tokens)
        # Strong lexical match can support a claim only when key numbers and
        # negation polarity agree. This intentionally does not infer meaning.
        policy_numbers = set(re.findall(r"\b\d+(?:\.\d+)?\b", sentence))
        if overlap >= 0.6 and claim_numbers == policy_numbers and claim_negation == bool(policy_tokens & NEGATIONS):
            return "supported"
    if not any(claim_tokens & tokens(sentence) for sentence in policy_sentences):
        return "off topic"
    return "unsupported"


def contradiction(claim: str) -> str | None:
    """Recognize a few explicit conflicts specific to policy.txt."""
    words = set(re.findall(r"\b\w+\b", claim.casefold()))
    nums = {int(n) for n in re.findall(r"\b\d+\b", claim)}
    if "day" in words or "days" in words:
        if nums and nums != {30}:
            return "contradicts"
    if {"shipping", "fee"}.issubset(words) or {"shipping", "fees"}.issubset(words):
        if words & {"refundable", "refunded", "refundable"} and not (words & NEGATIONS):
            return "contradicts"
    if {"gift", "card"}.issubset(words) or {"gift", "cards"}.issubset(words):
        if "cash" in words and not (words & NEGATIONS):
            return "contradicts"
    if "refund" in words and words & {"immediate", "immediately"}:
        return "contradicts"
    return None


def missing_required_facts(answer: str) -> list[str]:
    answer_tokens = tokens(answer)
    missing = []
    for fact in REQUIRED_FACTS:
        fact_tokens = tokens(fact)
        if not fact_tokens or len(answer_tokens & fact_tokens) / len(fact_tokens) < 0.5:
            missing.append(fact)
    return missing


def check(reference: str, answer: str) -> dict:
    """Check each sentence/conjunction-sized claim with token heuristics."""
    policy_sentences = split_claims(reference)
    claims = split_claims(answer)
    verdicts = [
        {"claim": claim, "verdict": classify_claim(claim, policy_sentences)}
        for claim in claims
    ]
    supported = sum(item["verdict"] == "supported" for item in verdicts)
    missing = missing_required_facts(answer)
    aggregate = (
        "unsupported" if not verdicts or supported == 0
        else "supported" if supported == len(verdicts)
        else "in between"
    )
    return {"verdict": aggregate, "claims": verdicts, "missing_required_facts": missing}


def run_examples(policy_path: Path, examples_path: Path) -> bool:
    policy = policy_path.read_text(encoding="utf-8")
    examples = json.loads(examples_path.read_text(encoding="utf-8"))
    ok = True
    for example in examples:
        result = check(policy, example["answer"])
        passed = result["verdict"] == example["expected"]
        ok &= passed
        print(f"{'PASS' if passed else 'FAIL'} {example['name']}: {result['verdict']} (expected {example['expected']})")
        for item in result["claims"]:
            print(f"  [{item['verdict']}] {item['claim']}")
        if result["missing_required_facts"]:
            print("  [missing required facts]")
            for fact in result["missing_required_facts"]:
                print(f"    - {fact}")
    return ok


def main() -> int:
    here = Path(__file__).resolve().parent
    args = sys.argv[1:]
    if args in ([], ["--examples"]):
        return 0 if run_examples(here / "policy.txt", here / "examples.json") else 1
    if len(args) == 2:
        policy = Path(args[0]).read_text(encoding="utf-8")
        print(json.dumps(check(policy, args[1]), indent=2, ensure_ascii=False))
        return 0
    print("Usage: python checker.py [--examples | POLICY_FILE ANSWER]")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
