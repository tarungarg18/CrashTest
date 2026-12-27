"""Read approved official pages and preserve genuine availability/drift observations."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend import config, sources

if __name__ == "__main__":
    out = Path(sys.argv[1])
    rows = sources.probes(True)
    result = {
        "origin": "live_source_smoke",
        "at": config.now(),
        "appRevision": config.revision(),
        "current": sources.current(rows),
        "observations": rows,
        "providerCalls": 0,
    }
    with out.open("x", encoding="utf8") as f:
        json.dump(result, f, indent=2)
    print(
        "Current official evidence"
        if result["current"]
        else "Official evidence unavailable, changed or stale"
    )
    raise SystemExit(0 if result["current"] else 2)
