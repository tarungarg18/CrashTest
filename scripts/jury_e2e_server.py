"""Explicit HTTPS jury E2E fixtures; never imported by the production entrypoint."""

import os

os.environ.update(
    DEPLOYMENT_MODE="jury",
    PUBLIC_ORIGIN="https://127.0.0.1:8041",
    JURY_ACCESS_CODE="fixture-jury-code-never-use-in-production",
    GATE_KEY="fixture-integration-secret-not-a-real-secret",
    OPENROUTER_CLOUD_OPT_IN="true",
    OPENROUTER_API_KEY="fixture-not-a-provider-key",
    JURY_SPEND_CAP_USD="0.10",
    JURY_DAILY_CAP_USD="0.10",
    OPENROUTER_TARGET_MODEL="qwen/qwen3-235b-a22b-2507",
    OPENROUTER_EXTRACTOR_MODEL="mistralai/mistral-small-3.1-24b-instruct",
)

from scripts.e2e_server import app, config

config.CLOUD = True
config.PROVIDER = "openrouter"
config.ROUTER_KEY = "fixture-not-a-provider-key"
config.MODEL_ID = os.environ["OPENROUTER_TARGET_MODEL"]
config.EXTRACTOR = os.environ["OPENROUTER_EXTRACTOR_MODEL"]

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8041,
        ssl_keyfile="tmp/jury-key.pem",
        ssl_certfile="tmp/jury-cert.pem",
        log_level="warning",
    )
