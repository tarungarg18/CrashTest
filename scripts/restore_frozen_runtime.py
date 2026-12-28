"""Restore original runtime newline bytes in the clean rc.2 review worktree only."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def restore(target):
    target = target.resolve()
    if target == ROOT or not (target / ".git").exists():
        raise ValueError("Use the separate clean rc.2 worktree")
    config = json.loads(
        (ROOT / "evaluation/v3-runtime-line-endings.json").read_text(encoding="utf8")
    )
    head = subprocess.check_output(
        ["git", "-C", str(target), "rev-parse", "HEAD"], text=True
    ).strip()
    if (
        head != config["baselineCommit"]
        or subprocess.run(
            ["git", "-C", str(target), "diff", "--quiet", "--", "backend"], check=False
        ).returncode
    ):
        raise ValueError("Expected an unchanged rc.2 backend checkout")
    for p in (target / "backend").glob("*.py"):
        b = p.read_bytes().replace(b"\r\n", b"\n")
        if p.name not in config["lfBackendFiles"]:
            b = b.replace(b"\n", b"\r\n")
        p.write_bytes(b)
    actual = subprocess.check_output(
        [
            sys.executable,
            "-c",
            "from backend.config import revision; print(revision())",
        ],
        cwd=target,
        text=True,
    ).strip()
    frozen = json.loads((ROOT / "evaluation/v3/freeze.json").read_text(encoding="utf8"))
    expected = frozen["identity"]["appRevision"]
    if actual != expected:
        raise ValueError("Frozen backend digest still differs; do not score or execute")
    print("Original frozen backend digest restored:", actual)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("target", type=Path)
    a = p.parse_args()
    restore(a.target)
