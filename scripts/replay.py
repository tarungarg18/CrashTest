"""Verify deterministic trace hashes from exported JSON without a running server."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.lab import replay

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    files = (
        [args.folder] if args.folder.is_file() else sorted(args.folder.glob("D-*.json"))
    )
    count = 0
    for path in files:
        d = json.loads(path.read_text(encoding="utf8"))
        if not d.get("modeled"):
            continue
        if not replay(d)["matches"]:
            raise SystemExit("Mismatch: " + str(path))
        count += 1
    if not count:
        raise SystemExit("No replayable decisions.")
    print(count, "trace hashes match")
