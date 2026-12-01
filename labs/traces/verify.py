"""Checks an exercise: runs the programs or the collector, and looks at the traces they produce."""

import json
import os
import random
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

RECEIVER, TEMPO = "http://127.0.0.1:4398", "http://127.0.0.1:4397"
name, folder = sys.argv[1], Path(sys.argv[2])
processes: list[subprocess.Popen] = []


class Failure(Exception):
    pass


def need(condition: object, message: str) -> None:
    if not condition:
        raise Failure(message)


def wait(condition, seconds: float, message: str) -> None:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            if condition():
                return
        except (OSError, ValueError):
            pass
        time.sleep(0.2)
    raise Failure(message)


def start(command: list[str], log: Path, **environment: str) -> subprocess.Popen:
    process = subprocess.Popen(
        command, stdout=log.open("w"), stderr=subprocess.STDOUT, env={**os.environ, **environment}, cwd=folder
    )
    processes.append(process)
    return process


def answers(url: str) -> bool:
    try:
        urllib.request.urlopen(url, timeout=2).close()
    except urllib.error.HTTPError:
        pass
    return True


def attributes(items: list[dict]) -> dict:
    return {item["key"]: next(iter(item["value"].values()), None) for item in items}


def receiver(tmp: Path) -> Path:
    output = tmp / "spans.jsonl"
    start(["otelcol", "--config=/opt/receiver.yml"], tmp / "receiver.log", OUTPUT=str(output))
    wait(lambda: answers(f"{RECEIVER}/v1/traces"), 20, "the receiver does not start")
    return output


def spans(output: Path) -> list[dict]:
    result = []
    for line in output.read_text().splitlines() if output.exists() else []:
        try:
            document = json.loads(line)
        except ValueError:
            continue  # It is still being written.
        for resource in document["resourceSpans"]:
            owner = attributes(resource.get("resource", {}).get("attributes", []))
            for scope in resource["scopeSpans"]:
                for span in scope["spans"]:
                    result.append(span | {"resource": owner, "attr": attributes(span.get("attributes", [])),
                                          "service": owner.get("service.name"), "parent": span.get("parentSpanId", "")})
    return result


def settled(output: Path, minimum: int, seconds: float = 20) -> list[dict]:
    """Waits for the minimum, and until nothing new arrives."""
    end, last, quiet = time.monotonic() + seconds, -1, 0
    while time.monotonic() < end and (quiet < 6 or last < minimum):
        time.sleep(0.25)
        count = len(spans(output))
        quiet = quiet + 1 if count == last else 0
        last = count
    return spans(output)


def failed(span: dict) -> bool:
    return span.get("status", {}).get("code") == 2


def program(tmp: Path, file: str, **environment: str) -> subprocess.CompletedProcess:
    done = subprocess.run(
        [sys.executable, "-u", file], cwd=folder, capture_output=True, text=True, timeout=40,
        env={**os.environ, "OTEL_EXPORTER_OTLP_ENDPOINT": RECEIVER, "OTEL_SERVICE_NAME": "shop", **environment},
    )
    need(done.returncode == 0, f"{file} fails: {done.stderr.strip()[-400:]}")
    return done


# ---------------------------------------------------------------- programs


def check_propagation(tmp: Path) -> None:
    output = receiver(tmp)
    common = {"OTEL_EXPORTER_OTLP_ENDPOINT": RECEIVER, "OTEL_BSP_SCHEDULE_DELAY": "200", "ORDERS_URL": "http://127.0.0.1:8301/orders"}
    start([sys.executable, "-u", "orders.py"], tmp / "orders.log", PORT="8301", OTEL_SERVICE_NAME="orders", **common)
    start([sys.executable, "-u", "gateway.py"], tmp / "gateway.log", PORT="8302", OTEL_SERVICE_NAME="gateway", **common)
    for port, service in (("8301", "orders"), ("8302", "gateway")):
        try:
            wait(lambda port=port: answers(f"http://127.0.0.1:{port}/health"), 15, "")
        except Failure:
            raise Failure(f"{service} does not start: {(tmp / f'{service}.log').read_text()[-300:]}") from None
    # A caller that already has a trace, and another that does not.
    trace = f"{random.getrandbits(128):032x}"
    parent = f"{random.getrandbits(64):016x}"
    for headers in ({}, {"traceparent": f"00-{trace}-{parent}-01"}):
        try:
            urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8302/", headers=headers), timeout=10).close()
        except OSError as error:
            raise Failure(f"the gateway does not answer: {error}") from None
    found = settled(output, 6)
    traces: dict[str, list[dict]] = {}
    for span in found:
        traces.setdefault(span["traceId"], []).append(span)
    need(all(service in {s["service"] for s in found} for service in ("gateway", "orders")), "spans of some service are missing")
    need(trace in traces, "the gateway does not continue the trace of whoever calls it")
    need(len(traces) == 2, f"there are 2 requests, and {len(traces)} traces: the trace is cut")
    for group in traces.values():
        by_id = {s["spanId"]: s for s in group}
        server = [s for s in group if s["service"] == "orders" and s["kind"] == 2]
        need(len(server) == 1, "each request must have one server span of orders")
        client = by_id.get(server[0]["parent"])
        need(client and client["service"] == "gateway" and client["kind"] == 3, "the parent of orders must be the client span of the gateway")
        entry = by_id.get(client["parent"])
        need(entry and entry["service"] == "gateway" and entry["kind"] == 2, "the parent of the client span must be the server span of the gateway")
    need(any(s["parent"] == parent for s in traces[trace]), "the server span of the gateway must be a child of the caller")


def check_errors(tmp: Path) -> None:
    output = receiver(tmp)
    program(tmp, "service.py")
    found = {s["attr"].get("case"): s for s in settled(output, 4)}
    need(set(found) == {"ok", "database", "not-found", "retry"}, "there must be one span per case: ok, database, not-found and retry")
    need(failed(found["database"]), "the failure of the database is not marked as an error")
    events = [e for e in found["database"].get("events", []) if e["name"] == "exception"]
    need(len(events) == 1, "the exception must be recorded, once")
    recorded = attributes(events[0]["attributes"])
    need("ConnectionError" in str(recorded.get("exception.type")) and recorded.get("exception.stacktrace"), "the exception must have its type and stack trace")
    need(found["database"]["attr"].get("http.response.status_code") in ("500", 500), "the response must still be 500")
    need(not failed(found["not-found"]), "a 404 is an error of the client, not of the server")
    need(not failed(found["retry"]), "an attempt that failed, and then worked, is not an error of the operation")
    need(any(e["name"] == "exception" for e in found["retry"].get("events", [])), "the failed attempt must be recorded as an exception event")
    need(not failed(found["ok"]) and not found["ok"].get("events"), "a correct operation must have no error")


def check_names(tmp: Path) -> None:
    output = receiver(tmp)
    program(tmp, "service.py")
    found = settled(output, 40)
    need(len(found) == 40, "there must be 40 spans")
    names = {s["name"] for s in found}
    need(len(names) <= 2, f"there are {len(names)} different names: the name cannot include identifiers")
    need(names == {"GET /orders/{id}", "GET /users/{id}/cart"}, "the name must be the method and the template of the route")
    for span in found:
        need(span["attr"].get("http.route") == span["name"].removeprefix("GET "), "http.route must be the template")
        path = str(span["attr"].get("url.path"))
        need(path and "{" not in path, "the real path must be in url.path")
        key = "order.id" if "orders" in path else "user.id"
        need(str(span["attr"].get(key)) == path.split("/")[2], f"the identifier must be in {key}")


def check_logs(tmp: Path) -> None:
    output = receiver(tmp)
    lines = program(tmp, "service.py").stdout.splitlines()
    try:
        events = [json.loads(line) for line in lines]
    except ValueError:
        raise Failure("each line must be JSON") from None
    found = {s["attr"].get("order"): s for s in settled(output, 4) if "order" in s["attr"]}
    inside = [e for e in events if "order" in e]
    need(len(inside) == 4, "there must be one log per operation")
    for e in inside:
        span = found[e["order"]]
        need(e.get("trace_id") == span["traceId"], "the trace_id of the log is not that of its operation, in 32 hexadecimal digits")
        need(e.get("span_id") == span["spanId"], "the span_id of the log is not that of its operation, in 16 hexadecimal digits")
    outside = [e for e in events if "order" not in e]
    need(outside and all(not e.get("trace_id") for e in outside), "a log outside of any operation must not have a trace_id")


def check_queue(tmp: Path) -> None:
    output = receiver(tmp)
    program(tmp, "worker.py")
    found = settled(output, 6)
    sent = {s["attr"].get("order"): s for s in found if s["kind"] == 4}
    done = {s["attr"].get("order"): s for s in found if s["kind"] == 5}
    need(len(sent) == 3 and len(done) == 3, "there must be 3 spans of the producer and 3 of the consumer")
    need(len({s["traceId"] for s in sent.values()}) == 3, "each order must have its own trace")
    for order, consumer in done.items():
        producer = sent[order]
        child = consumer["traceId"] == producer["traceId"] and consumer["parent"] == producer["spanId"]
        linked = any(link["traceId"] == producer["traceId"] and link["spanId"] == producer["spanId"] for link in consumer.get("links", []))
        need(child or linked, "the consumer must be a child of the producer of its order, or have a link to it")


# ---------------------------------------------------------------- queries


def otlp(service: str, rows: list[dict], **resource: str) -> dict:
    def value(x: object) -> dict:
        return {"intValue": str(x)} if isinstance(x, int) else {"stringValue": x}

    def pack(items: dict) -> list[dict]:
        return [{"key": k, "value": value(v)} for k, v in items.items()]

    return {
        "resource": {"attributes": pack({"service.name": service, **resource})},
        "scopeSpans": [{"spans": [
            {"traceId": r["trace"], "spanId": r["id"], "parentSpanId": r.get("parent", ""), "name": r.get("name", "POST /orders"),
             "kind": r.get("kind", 2), "startTimeUnixNano": str(r["start"]), "endTimeUnixNano": str(r["start"] + r["ms"] * 10**6),
             "attributes": pack(r.get("attr", {})), "status": {"code": 2} if r.get("error") else {}} for r in rows]}],
    }


def send(url: str, resources: list[dict]) -> None:
    body = json.dumps({"resourceSpans": resources}).encode()
    urllib.request.urlopen(urllib.request.Request(f"{url}/v1/traces", body, {"Content-Type": "application/json"}), timeout=10).close()


def new(bits: int) -> str:
    return f"{random.getrandbits(bits):0{bits // 4}x}"


def load_tempo(tmp: Path, cases: list[tuple[str, list[tuple]]]) -> dict[str, str]:
    """cases: (name, chain of (service, ms, error)). Returns the trace of each one."""
    (tmp / "tempo.yml").write_text(Path("/opt/tempo.yml").read_text().replace("${DATA}", str(tmp / "tempo")))
    start(["tempo", f"-config.file={tmp}/tempo.yml"], tmp / "tempo.log")
    ids, resources = {}, []
    for case, chain in cases:
        trace, parent = new(128), ""
        ids[case] = trace
        for service, ms, error in chain:
            span = new(64)
            resources.append(otlp(service, [{"trace": trace, "id": span, "parent": parent, "ms": ms, "error": error,
                                             "start": time.time_ns() - 60 * 10**9}]))
            parent = span
    end = time.monotonic() + 60
    while True:
        try:
            send(TEMPO, resources)
            break
        except OSError:
            need(time.monotonic() < end, f"Tempo does not start: {(tmp / 'tempo.log').read_text()[-400:]}")
            time.sleep(0.5)
    wait(lambda: len(search("{}")) == len(ids), 60, "the traces do not reach Tempo")
    return ids


def search(query: str) -> set[str]:
    now = int(time.time())
    parameters = urllib.parse.urlencode({"q": query, "start": now - 3600, "end": now + 60, "limit": 200})
    with urllib.request.urlopen(f"http://127.0.0.1:3299/api/search?{parameters}", timeout=20) as answer:
        return {t["traceID"].zfill(32) for t in json.load(answer).get("traces") or []}


def compare(ids: dict[str, str], expected: set[str]) -> None:
    text = "\n".join(line for line in (folder / "query.traceql").read_text().splitlines() if not line.startswith("//")).strip()
    need(text, "query.traceql is empty")
    try:
        found = search(text)
    except urllib.error.HTTPError as error:
        raise Failure(f"Tempo rejects the query: {error.read().decode()[:300]}") from None
    names = {trace: case for case, trace in ids.items()}
    extra = sorted(names[t] for t in found if names[t] not in expected)
    missing = sorted(case for case in expected if ids[case] not in found)
    need(not extra, f"it returns too much: {', '.join(extra)}")
    need(not missing, f"it does not return: {', '.join(missing)}")


def check_query(tmp: Path) -> None:
    ids = load_tempo(tmp, [
        ("payments slow with an error", [("gateway", 900, True), ("payments", 800, True)]),
        ("payments slow with an error, inside of a correct gateway", [("gateway", 700, False), ("payments", 600, True)]),
        ("payments slow without an error", [("gateway", 900, False), ("payments", 800, False)]),
        ("payments fast with an error", [("gateway", 300, True), ("payments", 100, True)]),
        ("gateway slow with an error, payments correct", [("gateway", 900, True), ("payments", 100, False)]),
        ("other service slow with an error", [("gateway", 900, True), ("orders", 800, True)]),
        ("everything correct", [("gateway", 50, False), ("payments", 30, False)]),
    ])
    compare(ids, {"payments slow with an error", "payments slow with an error, inside of a correct gateway"})


def check_structure(tmp: Path) -> None:
    ids = load_tempo(tmp, [
        ("the failure of payments reaches the gateway", [("gateway", 90, True), ("orders", 80, True), ("payments", 70, True)]),
        ("the failure of payments reaches the gateway, without orders", [("gateway", 90, True), ("payments", 70, True)]),
        ("payments failed, but the gateway answered well", [("gateway", 90, False), ("orders", 80, False), ("payments", 70, True)]),
        ("only the gateway failed", [("gateway", 90, True), ("orders", 80, False), ("payments", 70, False)]),
        ("orders failed", [("gateway", 90, True), ("orders", 80, True), ("payments", 70, False)]),
        ("payments calls the gateway", [("payments", 90, True), ("gateway", 80, True)]),
        ("everything correct", [("gateway", 90, False), ("orders", 80, False), ("payments", 70, False)]),
    ])
    compare(ids, {"the failure of payments reaches the gateway", "the failure of payments reaches the gateway, without orders"})


# ---------------------------------------------------------------- collector


def collector(tmp: Path) -> Path:
    output = receiver(tmp)
    config = folder / "collector.yml"
    environment = {"OTLP_PORT": "4396", "DESTINATION": RECEIVER}
    checked = subprocess.run(["otelcol", "validate", f"--config={config}"], capture_output=True, text=True, env={**os.environ, **environment})
    need(checked.returncode == 0, f"collector.yml is not valid: {checked.stderr.strip()[:400]}")
    start(["otelcol", f"--config={config}", "--set=service::telemetry::metrics::level=none"], tmp / "collector.log", **environment)
    wait(lambda: answers("http://127.0.0.1:4396/v1/traces"), 20, "the collector does not start, or does not receive OTLP on its port")
    return output


def check_pipeline(tmp: Path) -> None:
    output = collector(tmp)
    trace = new(128)
    send("http://127.0.0.1:4396", [otlp("shop", [{"trace": trace, "id": new(64), "ms": 5, "start": time.time_ns(), "attr": {"order": 1}}])])
    found = settled(output, 1, 12)
    need(found, "the spans do not reach their destination")
    need(found[0]["traceId"] == trace, "another trace arrived")
    need(found[0]["resource"].get("deployment.environment.name") == "production", "deployment.environment.name=production is missing in the resource")
    need(found[0]["resource"].get("service.name") == "shop", "service.name must be kept")
    raw = subprocess.run(["otelcol", "print-config", f"--config={folder / 'collector.yml'}", "--format=json"],
                         capture_output=True, text=True, env={**os.environ, "OTLP_PORT": "4396", "DESTINATION": RECEIVER})
    need(raw.returncode == 0, f"the configuration cannot be read: {raw.stderr[-300:]}")
    order = json.loads(raw.stdout)["service"]["pipelines"]["traces"].get("processors") or []
    need(order and order[0].startswith("memory_limiter"), "memory_limiter must be the first processor")
    need(order[-1].startswith("batch"), "batch must be the last processor")


def check_sampling(tmp: Path) -> None:
    output = collector(tmp)
    groups: dict[str, set[str]] = {"error": set(), "slow": set(), "normal": set()}
    batches: list[list[dict]] = [[], []]
    for i in range(440):
        kind = "error" if i % 22 == 0 else "slow" if i % 22 == 1 else "normal"
        trace, root, now = new(128), new(64), time.time_ns()
        groups[kind].add(trace)
        ms = 1500 if kind == "slow" else 40
        # The error is in the child, and arrives later and separately, as in reality.
        batches[0].append(otlp("gateway", [{"trace": trace, "id": root, "ms": ms, "start": now}]))
        batches[1].append(otlp("payments", [{"trace": trace, "id": new(64), "parent": root, "ms": ms - 10, "start": now, "error": kind == "error"}]))
    for resources in batches:
        for i in range(0, len(resources), 110):
            send("http://127.0.0.1:4396", resources[i:i + 110])
        time.sleep(4)
    found = settled(output, 80, 40)
    counts: dict[str, int] = {}
    for span in found:
        counts[span["traceId"]] = counts.get(span["traceId"], 0) + 1
    need(counts, "nothing arrives")
    need(groups["error"] <= counts.keys(), f"{len(groups['error'] - counts.keys())} traces with errors are lost")
    need(groups["slow"] <= counts.keys(), f"{len(groups['slow'] - counts.keys())} slow traces are lost")
    need(all(value == 2 for value in counts.values()), "there are incomplete traces")
    part = len(groups["normal"] & counts.keys()) / len(groups["normal"])
    need(part > 0.02, "a part of the normal traces must be kept, to compare")
    need(part < 0.25, f"{part:.0%} of the normal traces are kept: the objective is 10%")


def check_sensitive(tmp: Path) -> None:
    output = collector(tmp)
    card, token, mail = "4111111111111111", new(64), "ana@example.com"
    private = {"user.email": mail, "http.request.header.authorization": f"Bearer {token}", "payment.card": card,
               "url.full": f"https://shop.example.com/pay?order=17&token={token}&page=2", "http.route": "/pay", "order.id": "1234567890123"}
    send("http://127.0.0.1:4396", [otlp("shop", [
        {"trace": new(128), "id": new(64), "ms": 5, "start": time.time_ns(), "attr": private},
        {"trace": new(128), "id": new(64), "ms": 5, "start": time.time_ns(), "attr": {"http.route": "/cart", "url.full": "https://shop.example.com/cart?page=3"}},
    ])])
    found = settled(output, 2, 12)
    need(len(found) == 2, "there must be 2 spans: do not discard them")
    text = json.dumps([s["attr"] for s in found])
    need(mail not in text, "the e-mail is stored")
    need(token not in text, "a token is stored: look at the header and at the URL")
    need(card not in text, "the number of a card is stored")
    pay = next((s["attr"] for s in found if s["attr"].get("http.route") == "/pay"), None)
    need(pay, "http.route was lost")
    need(pay.get("order.id") == "1234567890123", "order.id is not a card: it must be kept")
    need("order=17" in str(pay.get("url.full")) and "page=2" in str(pay.get("url.full")), "only the token of the URL must be hidden")
    need("https://shop.example.com/cart?page=3" in text, "other URLs must not change")


def main() -> int:
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            try:
                globals()[f"check_{name}"](Path(tmp))
            finally:
                for process in processes:
                    process.kill()
                    process.wait()
    except (Failure, subprocess.TimeoutExpired) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"Solved: {name}")
    return 0


sys.exit(main())
