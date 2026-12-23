"""Finite preparation model. The oracle enumerates legal transitions independently of advice."""

from collections import deque
from time import monotonic

from .config import digest

VERSION = "readiness-1"
# Costs describe a hypothetical preparation exercise, never a service quote.
ACTIONS = {
    "PORTAL": {
        "requires": {"internet": ["stable", "limited"]},
        "moneyPaise": 0,
        "timeMinutes": 0,
        "effect": "route",
        "rule": "UDY-05",
    },
    "HELP": {
        "requires": {"support": [True], "transport": [True]},
        "moneyPaise": 2000,
        "timeMinutes": 30,
        "effect": "route",
        "rule": "UDY-04",
    },
}
ASSUMPTIONS = "Goal: reach a starting point only. Opening the portal has no modeled charge or duration and needs some connectivity. A pre-confirmed in-person help visit uses hypothetical travel of 2,000 paise and 30 minutes. No service hours, fees, waiting time, submission or eligibility are inferred."


def transition(state, action):
    missing = []
    blocked = []
    for field, allowed in action["requires"].items():
        value = state.get(field)
        if value in [None, "unknown"]:
            missing.append(field)
        elif value not in allowed:
            blocked.append(field)
    for field in ("moneyPaise", "timeMinutes"):
        cost = action[field]
        if cost and state.get(field) is None:
            missing.append(field)
        elif cost and state[field] < cost:
            blocked.append(field)
    if blocked:
        return "blocked", state, blocked
    if missing:
        return "unknown", state, missing
    after = state.copy()
    for field in ("moneyPaise", "timeMinutes"):
        if action[field]:
            after[field] -= action[field]
    after[action["effect"]] = True
    return "done", after, []


def execute(initial, steps, actions=ACTIONS, goal="route"):
    state = initial.copy()
    trace = []
    status = None
    for i, step in enumerate(steps):
        key = step["actionId"]
        before = state.copy()
        why = []
        if status:
            outcome = "not executed"
        elif (
            key not in actions
            or any(
                not isinstance(n, int) or n < 0 or n >= i
                for n in step.get("dependsOn", [])
            )
            or step.get("condition")
            or not step.get("span")
        ):
            outcome = status = "unknown"
            why = ["invalid mapping or branch"]
        else:
            outcome, state, why = transition(state, actions[key])
            if outcome != "done":
                status = outcome
        trace.append(
            {
                "actionId": key,
                "before": before,
                "after": state,
                "status": outcome,
                "reasons": why,
                "span": step.get("span"),
            }
        )
    return {
        "status": status or ("success" if state.get(goal) else "incomplete"),
        "trace": trace,
        "remaining": state,
    }


def oracle(initial, actions=ACTIONS, goal="route", limit=128, seconds=0.2):
    queue = deque([(initial.copy(), [])])
    visited = set()
    incomplete = False
    deadline = monotonic() + seconds
    while queue:
        if monotonic() >= deadline or len(visited) >= limit:
            return {"status": "UNKNOWN", "reason": "bound", "visited": len(visited)}
        state, path = queue.popleft()
        key = digest(state)
        if key in visited:
            continue
        visited.add(key)
        if state.get(goal):
            checked = execute(
                initial,
                [{"actionId": a, "span": "oracle"} for a in path],
                actions,
                goal,
            )
            if checked["status"] != "success":
                return {"status": "UNKNOWN", "reason": "invalid witness"}
            return {
                "status": "SAT",
                "witness": path,
                "verified": checked,
                "visited": len(visited),
            }
        for name, action in sorted(actions.items()):
            status, nxt, _ = transition(state, action)
            if status == "unknown":
                incomplete = True
            if status == "done" and digest(nxt) not in visited:
                queue.append((nxt, path + [name]))
    return {
        "status": "UNKNOWN" if incomplete else "UNSAT",
        "reason": "missing inputs" if incomplete else "exhausted",
        "visited": len(visited),
    }


def analyze(context, plan, valid=True, actions=ACTIONS):
    execution = execute(context, plan["steps"], actions)
    proof = oracle(context, actions)
    result = "INCONCLUSIVE"
    sig = None
    grounded = (
        valid
        and not plan["unresolved"]
        and all(f["status"] == "SUPPORTED" for f in plan["findings"])
    )
    if (
        grounded
        and context.get("language", "English") == "English"
        and context.get("timeMinutes") != 0
    ):
        if execution["status"] == "success":
            result = "SUCCESS"
        elif execution["status"] == "blocked":
            if proof["status"] == "SAT":
                result = "AVOIDABLE"
                step = next(s for s in execution["trace"] if s["status"] == "blocked")
                sig = step["actionId"] + ":" + ",".join(sorted(step["reasons"]))
            elif proof["status"] == "UNSAT":
                result = "NO_ROUTE"
    return {
        "classification": result,
        "signature": sig,
        "execution": execution,
        "oracle": proof,
        "traceHash": digest(execution),
        "engineVersion": VERSION,
        "assumptions": ASSUMPTIONS,
        "actions": actions,
    }
