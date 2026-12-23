"""Independent application consuming only delivered content, via HTTP."""

import argparse
import json
import os
import urllib.request
import uuid

p = argparse.ArgumentParser()
p.add_argument(
    "advice",
    nargs="?",
    default="Udyam registration is free. No document uploads are required.",
)
p.add_argument("--control", action="store_true")
p.add_argument("--save")
p.add_argument("--base", default="http://127.0.0.1:8000")
args = p.parse_args()
body = {
    "workflowId": "udyam-readiness",
    "context": {"internet": "limited"},
    "requestId": uuid.uuid4().hex,
}
body.update({"sample": "negative"} if args.control else {"advice": args.advice})
req = urllib.request.Request(
    args.base + ("/v1/controls" if args.control else "/v1/advice/check"),
    data=json.dumps(body).encode(),
    headers={
        "Content-Type": "application/json",
        "X-Gate-Key": os.getenv("GATE_KEY", ""),
    },
)
with urllib.request.urlopen(req, timeout=200) as r:
    result = json.load(r)
print(
    result["decisionId"],
    result["verdict"],
    result["answer"],
    *result["unknowns"],
    sep="\n",
)
if args.save:
    with open(args.save, "w", encoding="utf8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
