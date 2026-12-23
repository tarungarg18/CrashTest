"""Exercise one authored detector control locally. No model, probes or persistent metrics."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.gate import decide
from backend.models import Context, Control

if __name__ == "__main__":
    req = Control(
        requestId="fixture-offline",
        sample="negative",
        context=Context(internet="limited"),
    )
    d = decide(req, "offline_fixture", rows=[], live_compile=False)
    print(
        json.dumps(
            {k: d[k] for k in ("origin", "verdict", "findings", "unknowns", "answer")},
            indent=2,
        )
    )
