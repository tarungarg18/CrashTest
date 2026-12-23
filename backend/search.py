"""Seeded designs, coverage-driven selection and verifiable deletion certificates."""

import random
from itertools import combinations

from .config import digest
from .engine import analyze


def candidates(base, variant, method, seed):
    diff = sorted(k for k, v in variant.items() if base[k] != v)
    sizes = {"single": [1], "pairwise": [1, 2]}.get(method, range(1, len(diff) + 1))
    result = [
        {k: variant[k] for k in combo}
        for size in sizes
        for combo in combinations(diff, size)
    ]
    random.Random(seed).shuffle(result)
    if method == "pairwise":
        result.sort(key=len)
    return result


def choose(queue, method, seen, near):
    if method != "adaptive":
        return queue.pop(0)

    def score(row):
        factors = set(row)
        pairs = set(combinations(sorted(row), 2))
        return (
            int(len(row) == 1 and not factors <= seen),
            len(pairs - seen) / max(len(row) ** 2, 1) if len(row) <= 2 else 0,
            len(factors & near),
            len(pairs - seen),
            -len(row),
        )

    idx = max(range(len(queue)), key=lambda i: score(queue[i]))
    result = queue.pop(idx)
    seen.update(result)
    seen.update(combinations(sorted(result), 2))
    return result


def minimize(base, context, evaluate):
    delta = {k: v for k, v in context.items() if v != base[k]}
    initial = evaluate(context)
    trials = []
    invalid = False
    if initial["classification"] != "AVOIDABLE" or not delta:
        return {
            "certified": False,
            "trials": [],
            "reason": "A verified variant failure is required.",
        }
    while delta:
        reduced = False
        for key in sorted(delta):
            subset = {k: v for k, v in delta.items() if k != key}
            candidate = base | subset
            check = evaluate(candidate)
            outcome = check["classification"]
            trials.append(
                {
                    "removed": key,
                    "remaining": subset,
                    "scenarioHash": digest(candidate),
                    "classification": outcome,
                    "signature": check["signature"],
                    "oracle": check["oracle"],
                    "traceHash": check["traceHash"],
                }
            )
            if outcome == "INCONCLUSIVE":
                invalid = True
            if outcome == "AVOIDABLE" and initial["signature"] == check["signature"]:
                delta = subset
                reduced = True
                break
        if not reduced:
            break
    return {
        "certified": bool(delta) and not invalid,
        "overrides": delta,
        "trials": trials,
        "signature": initial["signature"],
        "scope": "Frozen plan, same signature. One-factor deletions only.",
        "reason": "Unresolved deletion"
        if invalid
        else "Baseline also fails"
        if not delta
        else None,
    }


def deletion(d, base):
    return minimize(
        base,
        d["context"],
        lambda c: analyze(c, d["compiled"], d["sourcesValid"], d["modeled"]["actions"]),
    )
