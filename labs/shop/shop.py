"""A shop that generates its own traffic. The labs observe it.

/metrics                           metrics
/chaos?errors=0.3&latency=0.5      fraction of errors and added seconds
/alerts                            POST: receives alerts. GET: shows them
"""

import json
import os
import random
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

REQUESTS = Counter("shop_requests", "Requests handled", ["method", "route", "status"])
DURATION = Histogram(
    "shop_request_duration_seconds",
    "Time to handle a request",
    ["route"],
    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5),
)
QUEUE = Gauge("shop_queue_size", "Orders waiting")
# A design error, on purpose: one series per user.
BY_USER = Counter("shop_user_requests", "Requests per user", ["user_id"])

ROUTES = [("GET", "/products", 0.02), ("GET", "/cart", 0.04), ("POST", "/orders", 0.12)]
chaos = {"errors": 0.02, "latency": 0.0}
alerts: list[dict] = []


def traffic(users: int, rate: float) -> None:
    # The series exist from the beginning, so the first error is also an increase.
    for method, route, _ in ROUTES:
        for status in ("200", "404", "500"):
            REQUESTS.labels(method, route, status)
    while True:
        method, route, typical = random.choice(ROUTES)
        draw = random.random()
        status = "500" if draw < chaos["errors"] else "404" if draw > 0.97 else "200"
        REQUESTS.labels(method, route, status).inc()
        DURATION.labels(route).observe(random.lognormvariate(0, 0.5) * typical + chaos["latency"])
        QUEUE.set(random.randint(0, 20))
        if users:
            BY_USER.labels(str(random.randrange(users))).inc()
        time.sleep(1 / rate)


class Handler(BaseHTTPRequestHandler):
    def reply(self, body: bytes, kind: str = "application/json", status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        url = urlparse(self.path)
        if url.path == "/metrics":
            self.reply(generate_latest(), CONTENT_TYPE_LATEST)
        elif url.path == "/chaos":
            try:
                values = {k: float(v[0]) for k, v in parse_qs(url.query).items() if k in chaos}
            except ValueError:
                self.reply(b'{"error": "a number is expected"}', status=400)
                return
            chaos.update(values)
            self.reply(json.dumps(chaos).encode())
        elif url.path == "/alerts":
            self.reply(json.dumps(alerts).encode())
        else:
            self.reply(b'{"status": "ok"}')

    def do_POST(self) -> None:
        received = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        for alert in received["alerts"]:
            entry = {"status": alert["status"], "receiver": received["receiver"], "labels": alert["labels"]}
            alerts.append(entry)
            print(json.dumps(entry))
        del alerts[:-200]
        self.reply(b"{}")

    def log_message(self, *args: object) -> None:
        pass


if __name__ == "__main__":
    arguments = int(os.environ.get("USERS", "0")), float(os.environ.get("RATE", "20"))
    if arguments[1] > 0:
        threading.Thread(target=traffic, args=arguments, daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
