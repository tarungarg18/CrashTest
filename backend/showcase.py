"""One explicitly published recording. Never reads the visitor artifact store."""

import json

from . import config


def recorded_fee():
    return json.loads(
        (config.ROOT / "public_examples/recorded-fee-v1.json").read_text(
            encoding="utf8"
        )
    )
