"""Replay every exported modeled decision while retaining counts for records without traces."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.lab import replay


def audit(root):
    result = {}
    for path in sorted(root.rglob("D-*.json")):
        d = json.loads(path.read_text(encoding="utf8"))
        row = result.setdefault(
            path.parent.as_posix(), {"matched": 0, "withoutTrace": 0, "mismatches": []}
        )
        if not d.get("modeled"):
            row["withoutTrace"] += 1
        elif replay(d)["matches"]:
            row["matched"] += 1
        else:
            row["mismatches"].append(path.name)
    return result


if __name__ == "__main__":
    result = audit(Path("evidence"))
    with Path(sys.argv[1]).open("x", encoding="utf8") as f:
        json.dump(result, f, indent=2)
    print(sum(r["matched"] for r in result.values()), "matching traces")
    raise SystemExit(1 if any(r["mismatches"] for r in result.values()) else 0)
