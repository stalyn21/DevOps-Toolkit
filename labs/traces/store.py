"""Three services: gateway calls orders, and orders calls payments. ROLE chooses which one runs."""

import json
import logging
import os
import random
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import telemetry
from opentelemetry import propagate, trace
from opentelemetry._logs import set_logger_provider
from opentelemetry.exporter.otlp.proto.http._log_exporter import OTLPLogExporter
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from opentelemetry.trace import SpanKind, Status, StatusCode

ROLE = os.environ["ROLE"]
NEXT = {"gateway": "orders", "orders": "payments"}.get(ROLE)
tracer = telemetry.setup()
log = logging.getLogger("store")

# The logs also travel through OTLP, with the trace they belong to.
logs = LoggerProvider()
logs.add_log_record_processor(BatchLogRecordProcessor(OTLPLogExporter()))
set_logger_provider(logs)
log.addHandler(LoggingHandler(logger_provider=logs))


def call(service: str) -> int:
    url = f"http://{service}:8080/orders"
    attributes = {"http.request.method": "POST", "server.address": service}
    with tracer.start_as_current_span("POST /orders", kind=SpanKind.CLIENT, attributes=attributes) as span:
        headers: dict[str, str] = {}
        propagate.inject(headers)
        try:
            status = urllib.request.urlopen(urllib.request.Request(url, b"{}", headers), timeout=5).status
        except urllib.error.HTTPError as error:
            status = error.code
        except OSError as error:
            span.record_exception(error)
            status = 503
        span.set_attribute("http.response.status_code", status)
        if status >= 400:
            span.set_status(Status(StatusCode.ERROR))
        return status


def work() -> int:
    if NEXT:
        time.sleep(random.uniform(0.002, 0.01))
        return call(NEXT)
    time.sleep(random.lognormvariate(-3.5, 0.6) + (1.2 if random.random() < 0.02 else 0))
    return 502 if random.random() < 0.06 else 200


class Handler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        # The names of the headers arrive with any case, and extract() looks for them in lower case.
        parent = propagate.extract({name.lower(): value for name, value in self.headers.items()})
        attributes = {
            "http.request.method": "POST", "http.route": "/orders",
            # On purpose: the collector must remove it.
            "user.email": "ana@example.com",
        }
        with tracer.start_as_current_span("POST /orders", context=parent, kind=SpanKind.SERVER, attributes=attributes) as span:
            status = work()
            span.set_attribute("http.response.status_code", status)
            if status >= 500:
                span.set_status(Status(StatusCode.ERROR))
                log.error("request failed", extra={"fields": {"status": status}})
            else:
                log.info("request handled", extra={"fields": {"status": status}})
        self.send_response(status)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"{}")

    def log_message(self, *args: object) -> None:
        pass


def traffic() -> None:
    while True:
        try:
            urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8080/orders", b"{}"), timeout=10).close()
        except OSError:
            pass
        time.sleep(0.5)


if ROLE == "gateway":
    threading.Thread(target=traffic, daemon=True).start()
print(json.dumps({"message": f"{ROLE} started"}), flush=True)
ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
