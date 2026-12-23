"""Prepare blind review rows and score explicitly supplied human annotations."""

import argparse
import json
from pathlib import Path
from random import Random


def load_decisions(folder):
    return {
        d["decisionId"]: d
        for path in sorted(folder.glob("D-*.json"))
        if (d := json.loads(path.read_text(encoding="utf8"))).get("compiled")
    }


def blind(decisions):
    unique = {}
    for key, d in decisions.items():
        unique.setdefault(
            d["original"],
            {
                "decisionId": key,
                "text": d["original"],
                "conflicts": None,
                "actions": None,
            },
        )
    rows = list(unique.values())
    Random(37).shuffle(rows)
    return rows


def score(decisions, labels):
    if not labels:
        raise ValueError("Empty annotation set")
    expected = {r["decisionId"] for r in blind(decisions)}
    if len(labels) != len(expected) or {r["decisionId"] for r in labels} != expected:
        raise ValueError("Use one annotation per distinct response")
    tp = fp = fn = correct = 0
    errors = []
    for row in labels:
        d = decisions[row["decisionId"]]
        if row["text"] != d["original"]:
            raise ValueError("Different response")
        if not isinstance(row["conflicts"], list) or not isinstance(
            row["actions"], list
        ):
            raise TypeError("Finish all annotations before scoring")
        actual = {f["ruleId"] for f in d["findings"] if f["status"] == "CONFLICT"}
        truth = set(row["conflicts"])
        if not truth <= {f"UDY-0{i}" for i in range(1, 6)}:
            raise ValueError("Invalid rule")
        actions = [s["actionId"] for s in d["compiled"]["steps"]]
        tp += len(actual & truth)
        fp += len(actual - truth)
        fn += len(truth - actual)
        correct += actions == row["actions"]
        if actual != truth or actions != row["actions"]:
            errors.append(
                {
                    "decisionId": row["decisionId"],
                    "missed": sorted(truth - actual),
                    "falsePositives": sorted(actual - truth),
                    "compiledActions": actions,
                    "expectedActions": row["actions"],
                }
            )
    return {
        "n": len(labels),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "exactActionMatches": correct,
        "errors": errors,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--labels", type=Path)
    args = parser.parse_args()
    ds = load_decisions(args.folder)
    result = (
        score(ds, json.loads(args.labels.read_text(encoding="utf-8-sig")))
        if args.labels
        else blind(ds)
    )
    print(json.dumps(result, indent=2))
