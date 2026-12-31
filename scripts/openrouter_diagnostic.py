"""Compatibility wrapper for the read-only diagnostic shipped in the image."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.readiness import diagnostic

if __name__ == "__main__":
    print(json.dumps(diagnostic(), indent=2))
