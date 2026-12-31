"""Isolated HTTPS public fixtures, no paid inference or production import."""

import os

os.environ["DEPLOYMENT_MODE"] = "public"
os.environ["PUBLIC_ORIGIN"] = "https://127.0.0.1:8042"
os.environ["GATE_KEY"] = "fixture-operator-secret-never-use-in-production"
os.environ["OPENROUTER_CLOUD_OPT_IN"] = "true"
os.environ["OPENROUTER_TARGET_MODEL"] = "qwen/qwen3-235b-a22b-2507"
os.environ["OPENROUTER_EXTRACTOR_MODEL"] = "mistralai/mistral-small-3.1-24b-instruct"
os.environ["JURY_SPEND_CAP_USD"] = "1"
os.environ["JURY_DAILY_CAP_USD"] = "1"
from scripts.e2e_server import app, config, provider, scenario

fixture_generate = provider.generate


def generate(*args):
    if scenario["provider"] == "credits":
        raise provider.ProviderError(
            "AI credits or provider spending allowance are unavailable. (HTTP 402)",
            "HTTP_STATUS",
        )
    return fixture_generate(*args)


provider.generate = generate
config.CLOUD = True
config.MODEL_ID = os.environ["OPENROUTER_TARGET_MODEL"]
config.EXTRACTOR = os.environ["OPENROUTER_EXTRACTOR_MODEL"]
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8042,
        ssl_keyfile="tmp/jury-key.pem",
        ssl_certfile="tmp/jury-cert.pem",
        log_level="warning",
    )
