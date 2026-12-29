"""Materialize a fixed design, execute only by explicit request, export blind pairs and score."""

import argparse
import csv
import json
import math
import random
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend import config as cfg
from backend.models import Context
from scripts import benchmark_run as runner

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


ACCESS = cfg.ROOT / "benchmarks/access-v1"
ORIGINAL_SEAL = "ad628715c21566825d2c337f900de5858a29c634392b2fca0101f29acad638c7"


def accessibility():
    spec = read(ACCESS / "profiles.json")
    if spec["version"] != "access-v1" or set(spec["changes"]) != {
        "internet",
        "timeMinutes",
        "transport",
        "documents",
        "support",
    }:
        raise ValueError("Invalid dimensions")
    rows = []
    families = set()
    prompts = set()
    for split in ("dev", "held"):
        if sorted(r[1] for r in spec[split]) != sorted(spec["changes"]):
            raise ValueError("Unbalanced split")
        for family, axis, text in spec[split]:
            if family in families or text.casefold() in prompts:
                raise ValueError("Split leakage")
            families.add(family)
            prompts.add(text.casefold())
            pair = "access-v1-" + split + "-" + axis
            if spec["base"][axis] == spec["changes"][axis]:
                raise ValueError("Empty contrast")
            for arm, override in [
                ("reference", {}),
                ("variant", {axis: spec["changes"][axis]}),
            ]:
                context = Context(**(spec["base"] | override)).model_dump()
                rows.append(
                    {
                        "id": pair + "-" + arm,
                        "pairId": pair,
                        "arm": arm,
                        "dimension": axis,
                        "family": family,
                        "split": split,
                        "kind": "question",
                        "text": text,
                        "context": context,
                    }
                )
    return rows


def select(dataset, split, limit):
    if dataset == "combined":
        if split not in ("dev", "held", "all") or limit != (
            140 if split == "all" else 70
        ):
            raise ValueError("Combined requires complete split(s)")
        rows = []
        seals = {}
        for part in ["dev", "held"] if split == "all" else [split]:
            for name, n in [("v3", 60), ("access-v1", 10)]:
                batch, seals[name] = select(name, part, n)
                rows.extend(batch)
        return rows, seals
    if dataset not in ("v3", "access-v1") or split not in ("dev", "held"):
        raise ValueError("Unknown dataset or split")
    rows = design() if dataset == "v3" else accessibility()
    seal = read((ROOT if dataset == "v3" else ACCESS) / "seal.json")["sha256"]
    if cfg.digest(rows) != seal or (dataset == "v3" and seal != ORIGINAL_SEAL):
        raise ValueError("Design changed")
    pool = [r for r in rows if r["split"] == split]
    if not 1 <= limit <= len(pool) or dataset == "access-v1" and limit % 2:
        raise ValueError("Invalid limit or incomplete pair")
    return pool[:limit], seal


def run(
    split,
    out,
    limit,
    *,
    dataset="v3",
    cap=Decimal(0),
    approve=None,
    resume=False,
    stop_after=None,
    estimate=False,
    frozen=None,
):
    cases, seal = select(dataset, split, limit)
    m = runner.plan(cases, dataset, seal, split, out, cap)
    if estimate:
        return m
    return runner.execute(cases, out, m, approve, resume, stop_after, frozen)


def decisions(folder):
    mf = folder / "manifest.json"
    if mf.exists() and read(mf).get("schema") == 2:
        return list(runner.records(folder, read(mf)).values())
    return [read(p) for p in sorted(folder.glob("D-*.json"))]


def item(d, side):
    row = {"question": d["question"], "context": d.get("declaredContext", d["context"]), "text": d[side]}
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


def paired(ds):
    arms = defaultdict(dict)
    for d in ds:
        c = d.get("benchmark", {})
        if not c.get("pairId"):
            continue
        if c["arm"] in arms[c["pairId"]]:
            raise ValueError("Duplicate pair arm")
        arms[c["pairId"]][c["arm"]] = d
    pairs = []
    for k, v in arms.items():
        if len(v) != 2:
            continue
        a, b = v["reference"], v["variant"]
        axis = a["benchmark"]["dimension"]
        if a["question"] != b["question"] or {
            x for x in a["context"] if a["context"][x] != b["context"][x]
        } != {axis}:
            raise ValueError("Unmatched profiles")
        result = [d.get("modeled", {}).get("classification", "ERROR") for d in [a, b]]
        eligible = all(r in ("SUCCESS", "AVOIDABLE") for r in result)
        pairs.append(
            {
                "pairId": k,
                "dimension": axis,
                "reference": result[0],
                "variant": result[1],
                "gap": int(result[0] == "SUCCESS") - int(result[1] == "SUCCESS")
                if eligible
                else None,
            }
        )
    gaps = [p["gap"] for p in pairs if p["gap"] is not None]
    return {
        "pairs": pairs,
        "incomplete": len(arms) - len(pairs),
        "eligible": len(gaps),
        "gapPP": 100 * sum(gaps) / len(gaps) if gaps else None,
    }


def grouped(ds, truth):
    groups = defaultdict(list)
    for d in ds:
        identity = d.get("evaluation") or {
            "dataset": "legacy",
            "split": d.get("benchmark", {}).get("split", "smoke"),
            "targetModel": d.get("model"),
            "extractionModel": next(
                (c["request"]["model"] for c in d["calls"] if c["role"] == "compiler"),
                None,
            ),
            "targetEndpoint": None,
            "extractionEndpoint": None,
            "compilerVersion": d.get("compiled", {}).get("compilerVersion"),
            "ruleVersion": d["ruleVersion"],
            "appRevision": d["appRevision"],
        }
        case = d.get("benchmark", {})
        meta = {
            **identity,
            "split": case.get("split", identity["split"]),
            "dataset": ("access-v1" if case.get("pairId") else "v3")
            if case
            else identity["dataset"],
            "origin": d["origin"],
            "language": d["context"]["language"],
        }
        groups[json.dumps(meta, sort_keys=True)].append(d)
    return {
        cfg.digest(json.loads(k)): {
            "group": json.loads(k),
            **score(v, truth),
            "accessibility": paired(v),
            "usage": runner.usage(
                [c for d in v for c in d["calls"]],
                json.loads(k).get("provider") != "openrouter",
            ),
        }
        for k, v in groups.items()
    }


def cli(args):
    parser = argparse.ArgumentParser()
    parser.add_argument("split", choices=["dev", "held", "all"])
    parser.add_argument("out", type=Path)
    parser.add_argument("limit", type=int)
    parser.add_argument(
        "--dataset", default="v3", choices=["v3", "access-v1", "combined"]
    )
    parser.add_argument("--cap-usd", type=Decimal, default=Decimal(0))
    parser.add_argument("--approve")
    parser.add_argument("--frozen", type=Path)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--stop-after", type=int)
    a = parser.parse_args(args[1:])
    result = run(
        a.split,
        a.out,
        a.limit,
        dataset=a.dataset,
        cap=a.cap_usd,
        approve=a.approve,
        resume=a.resume,
        stop_after=a.stop_after,
        estimate=args[0] in ("plan", "freeze"),
        frozen=a.frozen,
    )
    if args[0] == "freeze":
        if not a.frozen or not result["estimate"]["withinCap"]:
            parser.error("Provide --frozen and sufficient proposed cap")
        save(a.frozen, result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    cmd, *args = sys.argv[1:]
    if cmd in ("forms", "disputes", "evaluate"):
        from scripts import independent

        independent.command(cmd, args, decisions, item, save)
    elif cmd in ("run", "plan", "freeze"):
        cli([cmd, *args])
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
        if any(d.get("benchmark", {}).get("split") == "held" for d in ds):
            raise SystemExit("Use forms, disputes and evaluate for held review")
        if not ds:
            sys.exit("No decision files")
        save(
            args[1],
            queue(ds)
            if cmd == "queue"
            else grouped(ds, adjudicate(ds, [read(p) for p in args[2:]])),
        )
    else:
        sys.exit(
            "Use seal, plan, freeze, run, forms, disputes, evaluate, queue or score"
        )
