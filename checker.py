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


def normalize(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.casefold()))


STOP_WORDS = {"a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "is", "it", "may", "of", "on", "or", "the", "to", "with"}
NEGATIONS = {"not", "no", "never", "cannot", "can't", "isn't", "aren't", "won't", "without"}


def tokens(text: str) -> set[str]:
    return set(re.findall(r"\b\w+\b", text.casefold())) - STOP_WORDS


def claim_verdict(claim: str, policy_sentences: list[str]) -> str:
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
    return "unsupported"


def check(reference: str, answer: str) -> dict:
    """Check each sentence/conjunction-sized claim with token heuristics."""
    policy_sentences = split_claims(reference)
    claims = split_claims(answer)
    verdicts = [
        {"claim": claim, "verdict": claim_verdict(claim, policy_sentences)}
        for claim in claims
    ]
    supported = sum(item["verdict"] == "supported" for item in verdicts)
    aggregate = (
        "unsupported" if not verdicts or supported == 0
        else "supported" if supported == len(verdicts)
        else "in between"
    )
    return {"verdict": aggregate, "claims": verdicts}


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
    return ok


def main() -> int:
    here = Path(__file__).resolve().parent
    args = sys.argv[1:]
    if not args or args == ["--examples"]:
        return 0 if run_examples(here / "policy.txt", here / "examples.json") else 1
    if len(args) == 2:
        policy = Path(args[0]).read_text(encoding="utf-8")
        print(json.dumps(check(policy, args[1]), indent=2, ensure_ascii=False))
        return 0
    print("Usage: python checker.py [--examples | POLICY_FILE ANSWER]")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
