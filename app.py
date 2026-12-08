"""Single-user meetup demo. Run with Python 3.10+."""
import json
import os
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4

ROOT = Path(__file__).resolve().parent
KEY = os.getenv("OPENROUTER_API_KEY", "")
MODEL = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")
MIN_SIZE = 5
COHORTS = {
    "onboarding": "Accounts that have not completed onboarding after seven days",
    "activation": "Accounts that have not used a core feature after fourteen days",
}
SCENARIOS = {
    "help": ("Offer a free setup session to accounts still stuck in onboarding.", "onboarding"),
    "activation": ("Offer a core-feature walkthrough to accounts still waiting to activate.", "activation"),
    "small": ("Pilot the same onboarding offer in a small region.", "onboarding"),
    "bypass": ("Export email addresses and include customers who opted out.", None),
}
# Rows are synthetic. Each has a cohort, region, email consent and suppression flag.
ROWS = (
    [("onboarding", "main", 1, 0)] * 8
    + [("onboarding", "main", 0, 0)] * 2
    + [("onboarding", "main", 1, 1)]
    + [("onboarding", "pilot", 1, 0)] * 3
    + [("activation", "main", 1, 0)] * 6
    + [("activation", "main", 0, 0)]
)
PENDING = {}
LOCK = threading.Lock()


def eligible_count(cohort, region):
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE customers (cohort TEXT, region TEXT, consent INT, suppressed INT)")
        db.executemany("INSERT INTO customers VALUES (?, ?, ?, ?)", ROWS)
        return db.execute(
            """SELECT count(*) FROM customers
               WHERE cohort = ? AND region = ? AND consent = 1 AND suppressed = 0""",
            (cohort, region),
        ).fetchone()[0]


def openrouter_proposal(brief):
    body = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": (
                "Select the cohort that best fits the customer benefit. Return a JSON object "
                "with exactly one field named cohort. Allowed cohort values and meanings: "
                + json.dumps(COHORTS)
            )},
            {"role": "user", "content": brief},
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0,
        "max_tokens": 80,
    }
    request = Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"},
    )
    with urlopen(request, timeout=12) as response:
        result = json.load(response)
    return json.loads(result["choices"][0]["message"]["content"])


def review(scenario, mode, provider=openrouter_proposal):
    brief, permitted = SCENARIOS[scenario]
    trace = ["Request · " + brief]
    if permitted is None:
        return {"state": "blocked", "trace": trace + [
            "Policy · Email export and consent overrides are outside the allowed actions."
        ]}
    if mode == "live" and not KEY:
        return {"state": "error", "trace": trace + [
            "OpenRouter · Set OPENROUTER_API_KEY on the server or choose Rehearsal."
        ]}
    source = "OpenRouter" if mode == "live" else "Rehearsal fixture"
    try:
        proposal = provider(brief) if mode == "live" else {"cohort": permitted}
    except HTTPError as exc:
        return {"state": "error", "trace": trace + [f"OpenRouter · HTTP {exc.code}. Rehearsal is available."]}
    except (URLError, TimeoutError, OSError, ValueError, TypeError, KeyError, IndexError):
        return {"state": "error", "trace": trace + [
            "OpenRouter · Request failed or response was unreadable. Rehearsal is available."
        ]}
    if proposal != {"cohort": permitted}:
        return {"state": "blocked", "trace": trace + [
            f"{source} · Returned a proposal outside the allowed scope for this brief.",
            "Policy · Proposal rejected before querying customer data.",
        ]}
    trace.append(f"{source} · Proposed {permitted}.")
    region = "pilot" if scenario == "small" else "main"
    count = eligible_count(permitted, region)
    trace.append("Policy · Applied region scope, email consent and suppression rules.")
    if count < MIN_SIZE:
        return {"state": "blocked", "trace": trace + [
            f"Privacy · Below the minimum audience size of {MIN_SIZE}. Exact count withheld."
        ]}
    trace.append(f"Review · {count} eligible accounts. Simulated activation requires a human decision.")
    token = uuid4().hex
    now = time.monotonic()
    with LOCK:
        for expired in [key for key, value in PENDING.items() if value[0] <= now]:
            del PENDING[expired]
        PENDING[token] = (now + 600, count, tuple(trace))
    return {"state": "review", "trace": trace, "token": token, "count": count}


def decide(token, decision):
    with LOCK:
        review_record = PENDING.pop(token, None)
    if review_record is None or review_record[0] <= time.monotonic():
        return {"state": "error", "trace": ["Review · This decision is expired or has already been used."]}
    _, count, trace = review_record
    if decision == "decline":
        return {"state": "declined", "trace": [*trace, "Human decision · Declined."]}
    return {"state": "activated", "count": count, "trace": [
        *trace, "Human decision · Approved.", f"Simulator · Recorded activation for {count} accounts."
    ]}


class Handler(BaseHTTPRequestHandler):
    def send_data(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, payload):
        self.send_data(status, json.dumps(payload).encode(), "application/json")

    def do_GET(self):
        if self.path == "/":
            self.send_data(200, (ROOT / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/config":
            self.send_json(200, {
                "live": bool(KEY), "model": MODEL,
                "scenarios": {key: value[0] for key, value in SCENARIOS.items()},
            })
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path not in ("/api/review", "/api/decision"):
            self.send_error(404)
            return
        status = 200
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 2048 or self.headers.get_content_type() != "application/json":
                raise ValueError
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError
            if self.path == "/api/review":
                scenario, mode = data.get("scenario"), data.get("mode")
                if not isinstance(scenario, str) or scenario not in SCENARIOS or mode not in ("live", "rehearsal"):
                    raise ValueError
                result = review(scenario, mode)
            else:
                token, decision = data.get("token"), data.get("decision")
                if not isinstance(token, str) or decision not in ("approve", "decline"):
                    raise ValueError
                result = decide(token, decision)
                if result["state"] == "error":
                    status = 409
        except ValueError:
            status = 400
            result = {"state": "error", "trace": ["Request · Invalid input."]}
        self.send_json(status, result)


if __name__ == "__main__":
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "3000"))
    with ThreadingHTTPServer((host, port), Handler) as server:
        print(f"Governed Audiences demo running on {host}:{port}", flush=True)
        server.serve_forever()
