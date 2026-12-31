"""Protocol fields that must remain frozen across held execution and independent review."""

from pathlib import Path

from backend import config as cfg


def signature():
    root = Path(__file__).resolve().parent
    files = [
        root / n
        for n in (
            "independent.py",
            "independent_config.py",
            "publish_scores.py",
            "reviewer.html",
        )
    ]
    files.extend([cfg.ROOT / "requirements.txt", cfg.ROOT / "docs/INDEPENDENT.md"])
    return {
        "name": "independent-1",
        "timeoutSeconds": cfg.TIMEOUT,
        "sourceTTLHours": cfg.TTL,
        "files": {p.name: cfg.digest(p.read_text(encoding="utf8")) for p in files},
    }
