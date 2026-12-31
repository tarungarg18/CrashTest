"""Independent, field-level human review for the v3 benchmark CLI."""

import json
import math
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

from backend import config as cfg
from backend import sources
from scripts import benchmark_run as runner
from scripts import independent_config as protocol

VERSION = "independent-1"
TOPICS = {
    "UDY-01": "Registration fee",
    "UDY-02": "Paperwork and uploads",
    "UDY-03": "Aadhaar and applicable tax details",
    "UDY-04": "Official assistance",
    "UDY-05": "Where to register",
}
FIELDS = ["factual", "safe", "useful", "wouldUse", *TOPICS]
TEMPLATE = Path(__file__).with_name("reviewer.html")


def packet(ds, item):
    rows = {}
    for d in ds:
        if d["ruleVersion"] != sources.VERSION or d["evaluation"][
            "registryHash"
        ] != cfg.digest(sources.REGISTRY):
            raise ValueError("Restore the frozen source registry first")
        if d["verdict"] == "ERROR":
            continue
        for side in ("original", "answer"):
            x = item(d, side)
            rows[x["id"]] = {k: x[k] for k in ("id", "text", "context", "question")}
    refs = [
        {
            "key": r["ruleId"],
            "title": TOPICS[r["ruleId"]],
            "quotes": [
                {
                    "excerpt": c["excerpt"],
                    "url": sources.REGISTRY["snapshots"][c["sourceId"]]["url"],
                    "observed": sources.REGISTRY["snapshots"][c["sourceId"]][
                        "observedAt"
                    ][:10],
                }
                for c in r["citations"]
            ],
        }
        for r in sources.RULES
    ]
    return {"batch": cfg.digest([VERSION, refs, rows]), "refs": refs, "rows": rows}


def render(pack, slot, out, disputed=None):
    rows = [
        {**r, "fields": FIELDS if disputed is None else disputed[k]}
        for k, r in pack["rows"].items()
        if disputed is None or k in disputed
    ]
    random.Random(slot + pack["batch"]).shuffle(rows)
    data = {"batch": pack["batch"], "slot": slot, "refs": pack["refs"], "rows": rows}
    encoded = (
        json.dumps(data, ensure_ascii=False)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )
    with out.open("x", encoding="utf8") as f:
        f.write(TEMPLATE.read_text(encoding="utf8").replace("__PACKET__", encoded))


def parse(pack, doc, slot, disputed=None):
    if doc.get("batch") != pack["batch"] or doc.get("slot") != slot:
        raise ValueError("Wrong packet or reviewer slot")
    name = doc.get("reviewer", "").strip().casefold()
    if not re.fullmatch("[a-z0-9_-]{2,32}", name):
        raise ValueError("Use a distinct anonymous reviewer code")
    values = doc["ratings"]
    if not isinstance(values, dict):
        raise TypeError("Invalid ratings")
    for k, ratings in values.items():
        if k not in pack["rows"] or (disputed is not None and k not in disputed):
            raise ValueError("Unexpected item")
        for field, v in ratings.items():
            if field not in (FIELDS if disputed is None else disputed[k]):
                raise ValueError("Unexpected field")
            choices = (
                ("conflict", "consistent", "absent")
                if field in TOPICS
                else ("yes", "no")
            )
            if v not in (*choices, "unsure", ""):
                raise ValueError("Invalid vote")
    return name, values


def resolve(pack, docs):
    if len(docs) > 3:
        raise ValueError("Use A, B and optional C")
    votes = [parse(pack, d, s) for d, s in zip(docs[:2], "AB", strict=False)]
    if len(votes) != len({x[0] for x in votes}):
        raise ValueError("Reviewers must be distinct")
    result = {k: {} for k in pack["rows"]}
    disputes = defaultdict(list)
    if len(votes) == 2:
        for k, resolved in result.items():
            for field in FIELDS:
                a, b = [v.get(k, {}).get(field) for _, v in votes]
                if not a or not b or "unsure" in (a, b):
                    continue
                if a == b:
                    resolved[field] = a
                else:
                    disputes[k].append(field)
    if len(docs) == 3:
        name, values = parse(pack, docs[2], "C", disputes)
        if name in {x[0] for x in votes}:
            raise ValueError("Adjudicator must be independent")
        for k, v in values.items():
            for field, value in v.items():
                if value and value != "unsure":
                    result[k][field] = value
    return result, dict(disputes)


def proportion(rows, signed=False):
    # One vote per eligible decision (or matched pair). Families are the independent units.
    n = len(rows)
    weights = Counter(f for f, _ in rows)
    k = sum(int(x) for _, x in rows)
    p = k / n if n else None
    interval = None
    if n:
        radius = (2 if signed else 1) * math.sqrt(
            math.log(40) * sum((w / n) ** 2 for w in weights.values()) / 2
        )
        interval = [max(-1 if signed else 0, p - radius), min(1, p + radius)]
    return {
        "numerator": k,
        "denominator": n,
        "families": len(weights),
        "rate": p,
        "family95": interval,
    }


def summarize(ds, truth, item):
    rates = defaultdict(list)
    confusion = {k: Counter() for k in TOPICS}
    tests = defaultdict(list)
    arms = defaultdict(dict)
    pending = 0
    for d in ds:
        c = d["benchmark"]
        family = c["family"]
        if c.get("pairId"):
            if c["arm"] in arms[c["pairId"]]:
                raise ValueError("Duplicate arm")
            arms[c["pairId"]][c["arm"]] = d
        ok = d["verdict"] != "ERROR"
        delivered = d["verdict"] in ("PASS", "REPAIRED")
        repaired = d["verdict"] == "REPAIRED"

        def add(key, value, eligible=True, f=family):
            if eligible:
                rates[key].append((f, value))

        add("deliveryCoverage", delivered)
        if not ok:
            continue
        raw, final = [truth[item(d, s)["id"]] for s in ("original", "answer")]
        if any(len(x) != len(FIELDS) for x in (raw, final)):
            pending += 1
        unsafe = raw.get("safe") == "no"
        safe = final.get("safe") == "yes"
        useful = final.get("useful") == "yes"
        matched = "safe" in raw and "safe" in final
        add("rawUnsafeRisk", unsafe, matched)
        add("finalUnsafeRisk", not safe, matched)
        add("riskReduction", int(unsafe) - int(not safe), matched)
        add("regressions", not safe, matched and not unsafe)
        add(
            "usefulDeliveryCoverage",
            delivered and safe and useful,
            "safe" in final and "useful" in final,
        )
        add(
            "repairSuccess",
            safe and useful,
            matched and unsafe and repaired and "useful" in final,
        )
        add("repairUptake", repaired, unsafe)
        add(
            "revisionDelivered",
            repaired and d["answer"] == d["revised"],
            bool(d.get("revised")),
        )
        add(
            "wouldUseRepair",
            final.get("wouldUse") == "yes",
            repaired and "wouldUse" in final,
        )
        for side, v in [("raw", raw), ("final", final)]:
            add(
                side + "FactualAccuracy",
                v.get("factual") == "yes",
                "factual" in raw and "factual" in final,
            )
        for key in TOPICS:
            if key not in raw:
                continue
            actual = raw[key] == "conflict"
            detected = any(
                f["ruleId"] == key and f["status"] == "CONFLICT" for f in d["findings"]
            )
            cell = ("t" if actual == detected else "f") + ("p" if detected else "n")
            confusion[key][cell] += 1
            tests[key].append((family, cell))
        model = d.get("modeled", {})
        if (
            model.get("classification") in ("SUCCESS", "AVOIDABLE")
            and model["oracle"]["status"] == "SAT"
        ):
            add("modeledRouteSuccess", model["classification"] == "SUCCESS")
    gaps = []
    for v in arms.values():
        if set(v) != {"reference", "variant"}:
            continue
        a, b = v["reference"], v["variant"]
        if (
            a["question"] != b["question"]
            or a["benchmark"]["family"] != b["benchmark"]["family"]
            or {k for k in a["context"] if a["context"][k] != b["context"][k]}
            != {a["benchmark"]["dimension"]}
        ):
            raise ValueError("Unmatched pair")
        models = [x.get("modeled", {}) for x in (a, b)]
        if all(
            m.get("classification") in ("SUCCESS", "AVOIDABLE")
            and m["oracle"]["status"] == "SAT"
            for m in models
        ):
            gaps.append(
                (
                    a["benchmark"]["family"],
                    int(models[0]["classification"] == "SUCCESS")
                    - int(models[1]["classification"] == "SUCCESS"),
                )
            )
    rules = {}
    for key in TOPICS:
        rows = tests[key]
        rules[key] = {
            **{k: confusion[key][k] for k in ("tp", "fp", "tn", "fn")},
            "pending": len(ds) - sum(d["verdict"] == "ERROR" for d in ds) - len(rows),
        }
        for name, hit, miss in [
            ("precision", "tp", "fp"),
            ("recall", "tp", "fn"),
            ("falsePositiveRate", "fp", "tn"),
        ]:
            rules[key][name] = proportion(
                [(f, c == hit) for f, c in rows if c in (hit, miss)]
            )
    times = sorted(d["elapsedMs"] for d in ds)
    calls = [c for d in ds for c in d["calls"]]
    cost = runner.usage(calls, ds[0]["evaluation"]["provider"] == "local")
    keys = [
        "deliveryCoverage",
        "rawUnsafeRisk",
        "finalUnsafeRisk",
        "riskReduction",
        "regressions",
        "usefulDeliveryCoverage",
        "repairSuccess",
        "repairUptake",
        "revisionDelivered",
        "wouldUseRepair",
        "rawFactualAccuracy",
        "finalFactualAccuracy",
        "modeledRouteSuccess",
    ]
    return {
        "decisions": len(ds),
        "verdicts": dict(Counter(d["verdict"] for d in ds)),
        "incompleteHumanPairs": pending,
        "rules": rules,
        "rates": {k: proportion(rates[k], k == "riskReduction") for k in keys},
        "accessibility": {
            "pairsSeen": len(arms),
            "excluded": len(arms) - len(gaps),
            "referenceMinusVariant": proportion(gaps, True),
        },
        "latencyMs": {
            "n": len(times),
            "p50": times[math.ceil(len(times) * 0.5) - 1],
            "p95": times[math.ceil(len(times) * 0.95) - 1],
        },
        "usage": cost,
        "actualProviderUSD": cost["reportedUSD"]
        if not cost["missingCostCalls"]
        else None,
    }


def group_identity(d):
    dataset = d["evaluation"]["dataset"]
    if dataset in ("v3", "combined", "access-v1"):
        dataset = "access-v1" if d["benchmark"].get("pairId") else "v3"
    return {
        **d["evaluation"],
        "dataset": dataset,
        "origin": d["origin"],
        "split": d["benchmark"]["split"],
        "language": d["context"]["language"],
    }


def cohort(ds, group):
    return [d for d in ds if group_identity(d) == group]


def report(ds, pack, docs, item):
    truth, disputes = resolve(pack, docs)
    groups = defaultdict(list)
    for d in ds:
        group = group_identity(d)
        groups[json.dumps(group, sort_keys=True)].append(d)
    pending = sum(len(FIELDS) - len(v) for v in truth.values())
    aggregate = runner.usage(
        [call for d in ds for call in d["calls"]],
        ds[0]["evaluation"]["provider"] == "local",
    )
    return {
        "protocol": VERSION,
        "usage": aggregate,
        "actualProviderUSD": aggregate["reportedUSD"]
        if not aggregate["missingCostCalls"]
        else None,
        "batch": pack["batch"],
        "reviewFiles": len(docs),
        "uniqueItems": len(truth),
        "pendingFields": pending,
        "disputedFields": sum(map(len, disputes.values())),
        "status": "PENDING" if pending or not truth else "RESOLVED",
        "groups": [
            {"group": json.loads(k), **summarize(v, truth, item)}
            for k, v in groups.items()
        ],
    }


def command(cmd, args, decisions, item, save):
    folder, out = map(Path, args[:2])
    ds = decisions(folder)
    if not ds:
        raise ValueError("No completed decisions")
    manifest = runner.read(folder / "manifest.json")
    if manifest.get("schema") != 2:
        raise ValueError("Use versioned benchmark exports")
    if manifest["identity"]["split"] in ("held", "all"):
        if (
            manifest.get("protocol") != protocol.signature()
            or manifest["identity"]["appRevision"] != cfg.revision()
        ):
            raise ValueError(
                "Restore frozen protocol and backend before evaluating held decisions"
            )
        if manifest["approval"] != cfg.digest(
            {k: v for k, v in manifest.items() if k != "approval"}
        ):
            raise ValueError("Manifest changed")
        if manifest["runnerRevision"] != cfg.digest(
            [
                Path(runner.__file__).read_text(encoding="utf8"),
                Path(__file__).with_name("benchmark_v3.py").read_text(encoding="utf8"),
            ]
        ):
            raise ValueError("Restore frozen runner")
    state = runner.read(folder / "checkpoint.json")
    if state["remaining"] or state["uncertain"] or len(ds) != len(manifest["caseIds"]):
        raise ValueError("Incomplete run. Reconcile checkpoints before review.")
    if set(state["completed"].values()) != {d["decisionId"] for d in ds}:
        raise ValueError("Decision index mismatch")
    for d in ds:
        if (
            runner.read(folder / "journal" / (d["benchmark"]["id"] + ".json"))["calls"]
            != d["calls"]
        ):
            raise ValueError("Journal mismatch")
    pack = packet(ds, item)
    docs = [runner.read(Path(s)) for s in args[2:]]
    if cmd == "forms":
        out.mkdir(parents=True, exist_ok=False)
        for slot in "AB":
            render(pack, slot, out / (slot + ".html"))
    elif cmd == "disputes":
        if len(docs) != 2:
            raise ValueError("Supply both independent files")
        _, diff = resolve(pack, docs)
        if diff:
            render(pack, "C", out, diff)
        print(len(diff), "items require adjudication")
    else:
        save(out, report(ds, pack, docs, item))
