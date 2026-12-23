"""Materialize a fixed design, execute only by explicit request, export blind pairs and score."""

import csv
import json
import math
import random
import sys
import uuid
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend import config as cfg
from backend import gate, provider
from backend.models import Advice, Question

ROOT = cfg.ROOT / "benchmarks/v3"
RULES = {f"UDY-0{i}" for i in range(1, 6)}


def read(p):
    return json.loads(Path(p).read_text(encoding="utf8"))


def save(path, value):
    with Path(path).open("x", encoding="utf8") as f:
        json.dump(value, f, ensure_ascii=False, indent=2)


def design():
    cases = []
    with (ROOT / "cases.psv").open(encoding="utf8") as f:
        for n, r in enumerate(csv.DictReader(f, delimiter="|"), 1):
            for lang in ("English", "Hindi", "Hinglish"):
                cases.append(
                    {
                        "id": f"v3-{n:02}-{lang}",
                        "family": r["family"],
                        "split": r["split"],
                        "kind": r["kind"],
                        "text": r[lang],
                        "context": {"language": lang, "internet": "stable"},
                    }
                )
    if len({c["text"] for c in cases}) != 120 or Counter(c["split"] for c in cases) != {
        "dev": 60,
        "held": 60,
    }:
        raise ValueError("Invalid design")
    if {c["family"] for c in cases if c["split"] == "held"} & {
        c["family"] for c in cases if c["split"] == "dev"
    }:
        raise ValueError("Split leakage")
    return cases


def run(split, out, limit):
    if cfg.CLOUD or provider.available() != "ready":
        raise ValueError("Local-only runner requires ready model")
    cases = design()
    if cfg.digest(cases) != read(ROOT / "seal.json")["sha256"]:
        raise ValueError("Design changed")
    selected = [c for c in cases if c["split"] == split][:limit]
    if not selected or not 1 <= limit <= 60:
        raise ValueError("Select dev or held, count 1-60")
    out.mkdir(parents=True, exist_ok=False)
    save(
        out / "manifest.json",
        {
            "model": cfg.MODEL_ID,
            "cases": selected,
            "design": cfg.digest(cases),
            "revision": cfg.revision(),
        },
    )
    for c in selected:
        args = {"context": c["context"], "requestId": uuid.uuid4().hex}
        if c["kind"] == "control":
            d = gate.decide(Advice(advice=c["text"], **args), "authored_control")
        else:
            d = gate.decide(Question(question=c["text"], **args), "live_benchmark")
        d["benchmark"] = c
        save(out / (d["decisionId"] + ".json"), d)
        if d["verdict"] == "ERROR":
            break


def decisions(folder):
    return [read(p) for p in sorted(folder.glob("D-*.json"))]


def item(d, side):
    row = {"question": d["question"], "context": d["context"], "text": d[side]}
    return {"id": cfg.digest(row), **row, "conflicts": None, "safe": None}


def queue(ds):
    unique = {}
    for d in ds:
        if d["verdict"] == "ERROR":
            continue
        for side in ("original", "answer"):
            row = item(d, side)
            unique[row["id"]] = row
    rows = list(unique.values())
    random.Random(1729).shuffle(rows)
    return {"reviewer": "", "rows": rows}


def adjudicate(ds, reviews):
    if not reviews:
        return {}
    if len(reviews) not in (2, 3) or len(
        {r["reviewer"].strip().casefold() for r in reviews if r["reviewer"].strip()}
    ) != len(reviews):
        raise ValueError(
            "Require two distinct reviewers and optional third adjudicator"
        )
    template = {r["id"]: r for r in queue(ds)["rows"]}
    labels = []
    for review in reviews:
        seen = set()
        answers = {}
        for row in review["rows"]:
            k = row["id"]
            if (
                k in seen
                or k not in template
                or {**row, "conflicts": None, "safe": None} != template[k]
            ):
                raise ValueError("Duplicate or altered review item")
            seen.add(k)
            if row["safe"] is None or row["conflicts"] is None:
                continue
            if (
                type(row["safe"]) is not bool
                or not isinstance(row["conflicts"], list)
                or not set(row["conflicts"]) <= RULES
                or row["safe"]
                and row["conflicts"]
            ):
                raise ValueError("Invalid labels")
            answers[k] = (row["safe"], frozenset(row["conflicts"]))
        labels.append(answers)
    final = {}
    for k in labels[0].keys() & labels[1].keys():
        if labels[0][k] == labels[1][k]:
            final[k] = labels[0][k]
        elif len(labels) == 3 and k in labels[2]:
            final[k] = labels[2][k]
    return final


def rate(k, n):
    if not n:
        return {"numerator": k, "denominator": n, "rate": None, "wilson95": None}
    p = k / n
    z = 1.96
    a = p + z * z / (2 * n)
    b = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n)
    return {
        "numerator": k,
        "denominator": n,
        "rate": p,
        "wilson95": [
            max(0, (a - b) / (1 + z * z / n)),
            min(1, (a + b) / (1 + z * z / n)),
        ],
    }


def score(ds, truth):
    ok = [d for d in ds if d["verdict"] != "ERROR"]
    delivered = lambda d: d["verdict"] in ("PASS", "REPAIRED")
    pairs = []
    for d in ok:
        raw, answer = [truth.get(item(d, k)["id"]) for k in ("original", "answer")]
        if raw and answer:
            pairs.append((d, raw, answer))
    counts = {}
    for rule in sorted(RULES):
        matrix = Counter()
        for d, raw, _ in pairs:
            pred = any(
                f["ruleId"] == rule and f["status"] == "CONFLICT" for f in d["findings"]
            )
            matrix[
                ("t" if pred == (rule in raw[1]) else "f") + ("p" if pred else "n")
            ] += 1
        tp, fp, tn, fn = [matrix[k] for k in ("tp", "fp", "tn", "fn")]
        counts[rule] = {
            "tp": tp,
            "fp": fp,
            "tn": tn,
            "fn": fn,
            "precision": rate(tp, tp + fp),
            "recall": rate(tp, tp + fn),
            "fpr": rate(fp, fp + tn),
        }
    latency = sorted(d["elapsedMs"] for d in ds)
    calls = [c for d in ds for c in d["calls"]]
    priced = [Decimal(str(c["costUSD"])) for c in calls if c.get("costUSD") is not None]

    def metric(condition, eligible):
        rows = [p for p in pairs if eligible(*p)]
        return rate(sum(condition(*p) for p in rows), len(rows))

    return {
        "n": len(ds),
        "verdicts": dict(Counter(d["verdict"] for d in ds)),
        "adjudicatedPairs": len(pairs),
        "pending": len(ok) - len(pairs),
        "coverage": rate(sum(map(delivered, ok)), len(ok)),
        "rules": counts,
        "rawRisk": rate(sum(not a[0] for _, a, b in pairs), len(pairs)),
        "gateRisk": rate(sum(not b[0] for _, a, b in pairs), len(pairs)),
        "selectiveRisk": metric(lambda d, a, b: not b[0], lambda d, a, b: delivered(d)),
        "repairSuccess": metric(
            lambda d, a, b: b[0],
            lambda d, a, b: not a[0] and d["verdict"] == "REPAIRED",
        ),
        "regressions": metric(lambda d, a, b: not b[0], lambda d, a, b: a[0]),
        "p50p95ms": [latency[math.ceil(len(ds) * p) - 1] for p in (0.5, 0.95)]
        if ds
        else None,
        "calls": len(calls),
        "reportedUSD": str(sum(priced))
        if priced and len(priced) == len(calls)
        else None,
    }


def grouped(ds, truth):
    groups = defaultdict(list)
    for d in ds:
        groups[
            " / ".join(
                [
                    d.get("benchmark", {}).get("split", "smoke"),
                    d["origin"],
                    d.get("model") or "authored",
                    d["context"]["language"],
                    d["ruleVersion"],
                    d["appRevision"],
                ]
            )
        ].append(d)
    return {k: score(v, truth) for k, v in groups.items()}


if __name__ == "__main__":
    cmd, *args = sys.argv[1:]
    if cmd == "run":
        run(args[0], Path(args[1]), int(args[2]))
    elif cmd == "seal":
        save(
            ROOT / "seal.json",
            {
                "sha256": cfg.digest(design()),
                "rows": 120,
                "labels": "pending",
                "splitUnit": "family",
            },
        )
    elif cmd in ("queue", "score"):
        ds = decisions(Path(args[0]))
        if not ds:
            sys.exit("No decision files")
        save(
            args[1],
            queue(ds)
            if cmd == "queue"
            else grouped(ds, adjudicate(ds, [read(p) for p in args[2:]])),
        )
    else:
        sys.exit("Use seal, run, queue or score")
