"""Checks an exercise: runs the real Loki and Alloy with known logs, and looks at the result."""

import json
import os
import random
import string
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime, timedelta
from pathlib import Path

LOKI = "http://127.0.0.1:3199"
name, folder = sys.argv[1], Path(sys.argv[2])
processes: list[subprocess.Popen] = []


class Failure(Exception):
    pass


def need(condition: object, message: str) -> None:
    if not condition:
        raise Failure(message)


def get(path: str, **parameters: object) -> dict:
    url = f"{LOKI}/loki/api/v1/{path}?{urllib.parse.urlencode(parameters)}"
    with urllib.request.urlopen(url, timeout=20) as answer:
        return json.load(answer)


def word(size: int = 10) -> str:
    return "".join(random.choices(string.ascii_lowercase, k=size))


def start_loki(tmp: Path) -> None:
    (tmp / "loki.yml").write_text(Path("/opt/loki.yml").read_text().replace("${DATA}", str(tmp / "loki")))
    processes.append(
        subprocess.Popen(
            ["loki", f"-config.file={tmp}/loki.yml"], stdout=subprocess.DEVNULL, stderr=(tmp / "loki.log").open("w")
        )
    )
    # It is tested with a real query: /ready waits 15 seconds even if it already works.
    wait(lambda: get("labels") is not None, 40, "Loki does not start")


def wait(condition, seconds: float, message: str) -> None:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            if condition():
                return
        except (OSError, urllib.error.URLError, ValueError):
            pass
        time.sleep(0.3)
    raise Failure(message)


def push(streams: list[tuple[dict, list[tuple[int, str]]]]) -> None:
    body = {"streams": [{"stream": labels, "values": [[str(ns), line] for ns, line in rows]} for labels, rows in streams]}
    request = urllib.request.Request(
        f"{LOKI}/loki/api/v1/push", json.dumps(body).encode(), {"Content-Type": "application/json"}
    )
    urllib.request.urlopen(request, timeout=20).close()


def entries() -> list[tuple[dict, int, str]]:
    """Everything stored, by time: (labels, nanoseconds, line)."""
    now = time.time_ns()
    result = get("query_range", query='{job=~".+"}', start=now - 2 * 86400 * 10**9, end=now + 3600 * 10**9, limit=5000)
    rows = [(s["stream"], int(ns), line) for s in result["data"]["result"] for ns, line in s["values"]]
    return sorted(rows, key=lambda row: row[1])


def streams() -> list[dict]:
    """Only the labels of the index: the structured metadata are not streams."""
    now = time.time_ns()
    return get("series", **{"match[]": '{job=~".+"}', "start": now - 2 * 86400 * 10**9, "end": now + 3600 * 10**9})["data"]


def run_alloy(tmp: Path, lines: list[str], expected: int) -> list[tuple[dict, int, str]]:
    """Runs the pipeline of the exercise over the lines, until the expected entries arrive."""
    config = folder / "config.alloy"
    checked = subprocess.run(["alloy", "validate", str(config)], capture_output=True, text=True)
    need(checked.returncode == 0, f"config.alloy is not valid:\n{(checked.stderr or checked.stdout)[:400]}")
    logs = tmp / "logs"
    logs.mkdir()
    (logs / "shop.log").write_text("".join(f"{line}\n" for line in lines))
    start_loki(tmp)
    environment = {**os.environ, "LOG_PATH": f"{logs}/*.log", "LOKI_URL": f"{LOKI}/loki/api/v1/push"}
    alloy = subprocess.Popen(
        ["alloy", "run", f"--storage.path={tmp}/alloy", "--server.http.listen-addr=127.0.0.1:12399", "--disable-reporting", str(config)],
        env=environment, stdout=subprocess.DEVNULL, stderr=(tmp / "alloy.log").open("w"),
    )
    processes.append(alloy)
    # Until nothing new arrives: a wrong pipeline can produce more or fewer entries.
    end, last, quiet = time.monotonic() + 45, -1, 0
    while time.monotonic() < end and quiet < 8:
        time.sleep(0.5)
        need(alloy.poll() is None, f"Alloy stopped:\n{(tmp / 'alloy.log').read_text()[-400:]}")
        try:
            count = len(entries())
        except (OSError, urllib.error.URLError):
            continue
        quiet = quiet + 1 if count == last and count > 0 else 0
        last = count
    return entries()


def moment(hours: float = 0) -> datetime:
    return datetime.now(UTC) - timedelta(hours=hours)


def event(level: str, message: str, when: datetime | None = None, **fields: object) -> str:
    base = {"ts": (when or moment()).isoformat(timespec="milliseconds"), "level": level, "service": "shop", "message": message}
    return json.dumps({**base, **fields})


# ---------------------------------------------------------------- programs


def check_structured(tmp: Path) -> None:
    (tmp / "run.py").write_text(
        "import sys, runpy\nsys.path.insert(0, sys.argv[1])\nimport shop_log as s\n"
        "log = s.get_logger()\n"
        "log.info('order created', extra={'fields': {'order_id': 'A-17', 'amount': 12.5}})\n"
        "log.warning('two\\nlines and \"quotes\"')\n"
        "try:\n    1 / 0\nexcept ZeroDivisionError:\n    log.exception('payment %s failed', 'P-9')\n"
        "log.debug('not shown')\n"
    )
    before = moment() - timedelta(seconds=2)
    done = subprocess.run(
        [sys.executable, "-B", str(tmp / "run.py"), str(folder)], capture_output=True, text=True, timeout=20,
        env={**os.environ, "TZ": "America/Guayaquil"},
    )
    need(done.returncode == 0, f"the program fails: {done.stderr.strip()[-300:]}")
    lines = done.stdout.splitlines()
    try:
        events = [json.loads(line) for line in lines]
        need(all(isinstance(item, dict) for item in events), "each line must be a JSON object")
    except ValueError:
        raise Failure("each line must be a JSON object, also with line breaks, quotes and exceptions") from None
    need(len(events) == 3, "there must be one line per event, from the level INFO")
    need([e.get("level") for e in events] == ["info", "warning", "error"], "the field 'level' is missing, or is not in lower case")
    need([e.get("message") for e in events] == ["order created", 'two\nlines and "quotes"', "payment P-9 failed"],
         "the field 'message' is missing, or is not the complete message")
    need(events[0].get("order_id") == "A-17" and events[0].get("amount") == 12.5, "the fields of the event are lost, or are not numbers")
    need("ZeroDivisionError" in str(events[2].get("exception")) and "Traceback" in str(events[2].get("exception")),
         "the field 'exception' must have the stack trace")
    for e in events:
        try:
            when = datetime.fromisoformat(str(e.get("ts")))
        except ValueError:
            raise Failure("the field 'ts' must be an ISO 8601 date") from None
        need(when.tzinfo is not None, "'ts' must include the time zone")
        need(before <= when <= moment() + timedelta(seconds=2), "'ts' is not the moment of the event")
        need(when.utcoffset() == timedelta(0), "'ts' must be in UTC")


# ---------------------------------------------------------------- queries


def load_shop(tmp: Path) -> dict:
    start_loki(tmp)
    now = time.time_ns()
    rows: dict[str, list] = {"info": [], "error": []}
    facts: dict = {"failed": set(), "errors": {}, "durations": {}}
    number = 0
    for route, errors, good in (("/cart", 4, 30), ("/orders", 9, 20), ("/products", 0, 40)):
        for index in range(errors + good):
            number += 1
            bad = index < errors
            # Values that look like a 500, in other fields.
            duration = random.choice((500, 502)) if not bad and index % 5 == 0 else random.randint(10, 400)
            line = event("error" if bad else "info", "request failed" if bad else "request handled", route=route,
                         status=random.choice((500, 502, 503)) if bad else random.choice((200, 404)),
                         duration_ms=duration, order=f"{number:05d}-500")
            rows["error" if bad else "info"].append((now - 60 * 10**9 + number * 10**6, line))
            if bad:
                facts["failed"].add(line)
            facts["errors"][route] = errors
            facts["durations"].setdefault(route, []).append(duration)
    # Other service, another job, and a line that is not JSON.
    other = [(now - 50 * 10**9 + i, event("error", "x", route="/cart", status=500, duration_ms=9000)) for i in range(7)]
    rows["info"].append((now - 40 * 10**9, "starting: status=500 is only a text"))
    push([({"job": "shop", "level": k}, v) for k, v in rows.items()] + [({"job": "billing", "level": "error"}, other)])
    return facts


def query() -> str:
    text = "\n".join(line for line in (folder / "query.logql").read_text().splitlines() if not line.startswith("#")).strip()
    need(text, "query.logql is empty")
    return text


def ask(kind: str) -> list:
    try:
        now = time.time_ns()
        if kind == "streams":
            answer = get("query_range", query=query(), start=now - 600 * 10**9, end=now + 10**9, limit=5000)
        else:
            answer = get("query", query=query(), time=now)
    except urllib.error.HTTPError as error:
        raise Failure(f"Loki rejects the query: {error.read().decode()[:300]}") from None
    need(answer["data"]["resultType"] == kind, f"the result must be of type {kind}, and is {answer['data']['resultType']}")
    return answer["data"]["result"]


def vector() -> dict[str, float]:
    result = ask("vector")
    need(all(set(item["metric"]) == {"route"} for item in result), "the result must only have the label 'route'")
    return {item["metric"]["route"]: float(item["value"][1]) for item in result}


def check_filter(tmp: Path) -> None:
    facts = load_shop(tmp)
    lines = {line for item in ask("streams") for _, line in item["values"]}
    need(lines, "the query returns nothing")
    need(not any(json.loads(x)["duration_ms"] == 9000 for x in lines if x.startswith("{")), "it returns lines of another job")
    need(lines <= facts["failed"], "it returns lines that are not a 5xx")
    need(lines == facts["failed"], "some 5xx are missing")


def check_metric(tmp: Path) -> None:
    facts = load_shop(tmp)
    expected = {route: count for route, count in facts["errors"].items() if count}
    need(vector() == expected, f"the result must be {expected}, and is {vector()}")


def check_latency(tmp: Path) -> None:
    facts = load_shop(tmp)
    result = vector()
    need(set(result) == set(facts["durations"]), "there must be one value per route")
    for route, values in facts["durations"].items():
        values.sort()
        position = 0.95 * (len(values) - 1)
        low = int(position)
        expected = values[low] + (values[min(low + 1, len(values) - 1)] - values[low]) * (position - low)
        need(abs(result[route] - expected) < 0.01, f"the p95 of {route} is {expected:.2f}, and the query gives {result[route]:.2f}")


# ---------------------------------------------------------------- pipelines


def check_labels(tmp: Path) -> None:
    users = [word() for _ in range(120)]
    lines = [event("info" if i % 10 else "error", "request", user_id=u, trace_id=word(32), route="/cart") for i, u in enumerate(users)]
    rows = run_alloy(tmp, lines, len(lines))
    need(len(rows) == len(lines), f"{len(lines)} entries were expected, and there are {len(rows)}")
    found = streams()
    need(len(found) <= 4, f"there are {len(found)} streams: some label has too many values")
    need({s.get("level") for s in found} == {"info", "error"}, "the label 'level' must be kept")
    need(not any({"user_id", "trace_id"} & set(s) for s in found), "user_id and trace_id cannot be labels")
    now = time.time_ns()
    target = json.loads(lines[7])["trace_id"]
    result = get("query_range", query=f'{{job="shop"}} | trace_id="{target}"', start=now - 3600 * 10**9, end=now + 10**10)["data"]["result"]
    need(len(result) == 1, "trace_id must be structured metadata, to search for it without reading the JSON")


def check_multiline(tmp: Path) -> None:
    trace = "\n".join(["Traceback (most recent call last):", '  File "/app/shop.py", line 10, in pay', "    charge(order)",
                       "", "ConnectionError: no answer"])
    stamp = moment().strftime("%Y-%m-%d %H:%M:%S")
    blocks = [f"{stamp} INFO order 1 created", f"{stamp} ERROR payment failed\n{trace}", f"{stamp} INFO order 2 created",
              f"{stamp} ERROR again\n{trace}", f"{stamp} INFO 2026 was a good year", f"{stamp} INFO last"]
    rows = [line for _, _, line in run_alloy(tmp, "\n".join(blocks).split("\n"), len(blocks))]
    need(len(rows) == len(blocks), f"there are {len(blocks)} events, and {len(rows)} entries arrive")
    need(sorted(rows) == sorted(blocks), "some event lost lines, or was mixed with another")


def check_timestamp(tmp: Path) -> None:
    # They arrive late: for example, after a fall of the network.
    moments = [moment(hours=1 + i / 60) for i in range(20)]
    lines = [event("info", f"event {i}", when) for i, when in enumerate(reversed(moments))]
    rows = run_alloy(tmp, lines, len(lines))
    need(len(rows) == len(lines), f"{len(lines)} entries were expected, and there are {len(rows)}")
    for _, ns, line in rows:
        when = datetime.fromisoformat(json.loads(line)["ts"])
        need(abs(ns / 10**9 - when.timestamp()) < 0.0015, "the time of the entry is not the 'ts' of the event")


def check_secret(tmp: Path) -> None:
    secrets = [word(16) for _ in range(4)]
    card = "4111111111111111"
    lines = [
        event("info", "login", user="ana", password=secrets[0]),
        event("info", "call", header=f"Authorization: Bearer {secrets[1]}"),
        event("info", f"GET /pay?order=17&token={secrets[2]}&page=2"),
        event("info", f"GET /pay?token={secrets[3]}"),
        event("info", "card", number=card, order="1234567890123"),
        event("info", "the password was changed", user="luis"),
    ]
    rows = [line for _, _, line in run_alloy(tmp, lines, len(lines))]
    need(len(rows) == len(lines), f"there must be {len(lines)} entries: do not discard them, hide only the secret")
    text = "\n".join(rows)
    for kind, secret in zip(("password", "Bearer", "token", "token"), secrets):
        need(secret not in text, f"a {kind} is stored")
    need(card not in text, "the number of a card is stored")
    need(all(x in text for x in ("ana", "luis", "order=17", "page=2", "GET /pay?", "the password was changed")), "too much is hidden")
    need("1234567890123" in text, "an order of 13 digits is not a card of 16")
    for row in rows:
        try:
            json.loads(row)
        except ValueError:
            raise Failure("the line must still be valid JSON") from None


def check_noise(tmp: Path) -> None:
    lines, keep = [], set()
    for i in range(60):
        kind = i % 6
        if kind < 3:
            lines.append(event("info", "request", route="/health", status=200, n=i))
            continue
        line = [event("error", "request", route="/health", status=503, n=i), event("info", "request", route="/cart", status=200, n=i),
                event("info", "reading /health of the provider", route="/orders", status=200, n=i)][kind - 3]
        lines.append(line)
        keep.add(line)
    rows = {line for _, _, line in run_alloy(tmp, lines, len(keep))}
    need(keep <= rows, "something important was lost: errors of /health, or other routes")
    need(rows == keep, "the successful checks of /health are still stored")


def main() -> int:
    try:
        with tempfile.TemporaryDirectory() as tmp:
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
