"""Checks an exercise: provokes the failures of production, and observes what happens."""

import csv
import hashlib
import http.client
import importlib.util
import itertools
import json
import os
import random
import resource
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import psycopg

name, folder = sys.argv[1], Path(sys.argv[2]).resolve()
STATE = Path.home() / ".exercise"
servers: list["Cluster"] = []
processes: list[subprocess.Popen] = []
leftovers: list[Path] = []


class Failure(BaseException):
    """Not an Exception: the programs being checked catch those."""


def need(condition: object, message: str) -> None:
    if not condition:
        raise Failure(message)


def wait(condition, seconds: float = 10, pause: float = 0.02):
    end = time.monotonic() + seconds
    while not (result := condition()) and time.monotonic() < end:
        time.sleep(pause)
    return result


def load(file: str):
    spec = importlib.util.spec_from_file_location("exercise", folder / file)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as error:
        raise Failure(f"{file} fails: {error!r}") from None
    return module


def start(script: str, *arguments: object, env: dict | None = None, **options) -> subprocess.Popen:
    """In its own session, to be able to kill it with its children."""
    process = subprocess.Popen(["bash", str(folder / script), *map(str, arguments)], env=env or os.environ, text=True,
                               stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True, **options)
    processes.append(process)
    return process


def kill(process: subprocess.Popen) -> None:
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    process.wait()


def run(script: str, *arguments: object, env: dict | None = None, timeout: float = 60, **options) -> tuple[int, str]:
    process = start(script, *arguments, env=env, **options)
    try:
        output, _ = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        kill(process)
        raise Failure(f"{script} did not end in {timeout} seconds") from None
    return process.returncode, output


class Cluster:
    """A PostgreSQL only for this verification."""

    def __init__(self, data: Path, options: str = "", create: bool = True):
        self.data, self.socket = data, Path(tempfile.mkdtemp(dir="/tmp"))
        self.options = f"-k {self.socket} -c listen_addresses= -c fsync=off {options}"
        if create:
            subprocess.run(["initdb", "-D", data, "-U", "dev", "--auth=trust", "-N"], check=True, capture_output=True)
        servers.append(self)

    def start(self, seconds: int = 30) -> bool:
        log = self.socket / "log"
        result = subprocess.run(["pg_ctl", "-D", self.data, "-w", "-t", str(seconds), "-l", log, "-o", self.options, "start"],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return result.returncode == 0

    def stop(self) -> None:
        subprocess.run(["pg_ctl", "-D", self.data, "-m", "immediate", "-w", "stop"], capture_output=True)

    def connect(self, database: str = "postgres", **options) -> psycopg.Connection:
        return psycopg.connect(host=str(self.socket), dbname=database, user="dev", **options)

    def sql(self, query: str, database: str = "postgres") -> list:
        with self.connect(database, autocommit=True) as connection:
            cursor = connection.execute(query)
            return cursor.fetchall() if cursor.description else []

    def env(self, database: str = "postgres", **extra) -> dict:
        return {**os.environ, "PGHOST": str(self.socket), "PGUSER": "dev", "PGDATABASE": database, **extra}


def cluster(tmp: Path, options: str = "") -> Cluster:
    server = Cluster(tmp / "pg", options)
    need(server.start(), "the PostgreSQL of the verification does not start")
    return server


# ---------------------------------------------------------------- incident


def incident_data(seed: int) -> tuple[list, list, dict, dict]:
    rnd = random.Random(seed)
    begin = datetime(2026, 3, 1, 8, 0, tzinfo=timezone.utc)
    first, length = rnd.randrange(90, 130), rnd.randrange(35, 60)
    rows, failed = [], 0
    for minute in range(240):
        total = rnd.randrange(900, 1100)
        errors = rnd.randrange(0, 4)
        if first <= minute < first + length:
            errors = rnd.randrange(60, 200)
            failed += errors
        # A spike of 2 minutes is not the incident, and neither is a long period under the 1%.
        elif minute in (40, 41):
            errors = rnd.randrange(60, 90)
        elif first + length <= minute < first + length + 5:
            errors = rnd.randrange(6, 9)  # 6/1099 > 0.5% and 8/900 < 1%
        rows.append((begin + timedelta(minutes=minute), total, errors))
    local = timezone(timedelta(hours=-5))
    detect = rnd.randrange(4, 12)
    ids = [f"e{n}" for n in rnd.sample(range(100, 999), 9)]

    def at(minute: int, identifier: str, kind: str, service: str, zone=timezone.utc) -> dict:
        return {"id": identifier, "time": (begin + timedelta(minutes=minute)).astimezone(zone).isoformat(), "type": kind, "service": service}

    events = [
        at(20, ids[0], "deploy", "checkout"),
        at(41, ids[1], "page", "checkout"),
        at(first - 3, ids[2], "config", "checkout", local),
        at(first - 1, ids[3], "deploy", "search"),
        at(first + detect, ids[4], "page", "checkout", local),
        at(first + detect - 2, ids[5], "page", "search"),
        at(first + detect + 6, ids[6], "flag", "checkout"),
        at(first + length - 1, ids[7], "rollback", "checkout", local),
        at(first + length + 20, ids[8], "deploy", "checkout"),
    ]
    rnd.shuffle(events)
    slo = {"service": "checkout", "objective": 0.999, "days": 30, "requests": rnd.randrange(20, 60) * 1_000_000}

    def text(minute: int) -> str:
        return (begin + timedelta(minutes=minute)).strftime("%Y-%m-%dT%H:%M:%SZ")

    report = {
        "start": text(first), "end": text(first + length), "detected": text(first + detect), "cause": ids[2], "mitigation": ids[7],
        "failed": failed, "minutes_to_detect": detect, "minutes_to_end": length,
        "budget_percent": round(100 * failed / (slo["requests"] * 0.001), 1),
    }
    return rows, events, slo, report


def prepare_incident() -> None:
    STATE.mkdir(exist_ok=True)
    seed = random.randrange(10**9)
    (STATE / "incident").write_text(str(seed))
    rows, events, slo, _ = incident_data(seed)
    with (folder / "requests.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["minute", "total", "errors"])
        writer.writerows((minute.strftime("%Y-%m-%dT%H:%M:%SZ"), total, errors) for minute, total, errors in rows)
    (folder / "events.jsonl").write_text("".join(json.dumps(event) + "\n" for event in events))
    (folder / "slo.json").write_text(json.dumps(slo, indent=2) + "\n")


def check_incident(tmp: Path) -> None:
    expected = incident_data(int((STATE / "incident").read_text()))[3]
    try:
        report = json.loads((folder / "report.json").read_text())
    except (ValueError, OSError) as error:
        raise Failure(f"report.json is not valid: {error}") from None
    need(isinstance(report, dict), "report.json must be an object")
    hints = {
        "start": "5 consecutive minutes or more, with more than 1%", "end": "the first minute after the incident",
        "detected": "the first page of this service, inside the incident, in UTC",
        "cause": "the last change of this service before the start. Mind the time zones", "mitigation": "the last action before the end",
        "failed": "the sum of the errors, from start to end", "budget_percent": "failed / (requests * (1 - objective))",
    }
    for key, value in expected.items():
        given = report.get(key)
        good = given == value if isinstance(value, str) else type(given) in (int, float) and abs(given - value) < 0.051
        need(good, f"{key} is not correct: {hints.get(key, 'the difference between both times')}")


# ---------------------------------------------------------------- resilience


def check_retry(tmp: Path) -> None:
    module = load("retry.py")
    need(hasattr(module, "Temporary") and hasattr(module, "call"), "retry.py must define Temporary and call")

    class World:
        def __init__(self, errors, duration=0.0):
            self.errors, self.now, self.sleeps, self.calls, self.duration = list(errors), 100.0, [], 0, duration

        def operation(self):
            self.calls += 1
            need(self.calls < 10_000, "it does not stop retrying")
            self.now += self.duration
            error = self.errors.pop(0) if self.errors else None
            if error is not None:
                raise error
            return "result"

        def sleep(self, seconds):
            need(seconds >= 0, "negative sleep")
            self.sleeps.append(seconds)
            self.now += seconds

        def call(self, **options):
            values = {"random": lambda: 0.5, **options}
            try:
                return module.call(self.operation, sleep=self.sleep, clock=lambda: self.now, **values)
            except Failure:
                raise
            except BaseException as error:
                return error

    def temporary(count, **options):
        return [module.Temporary(f"error {n}", **options) for n in range(count)]

    def close(a, b):
        return len(a) == len(b) and all(abs(x - y) < 1e-9 for x, y in zip(a, b))

    world = World([])
    need(world.call() == "result" and not world.sleeps, "a call that works must return its result, without sleeping")
    for error in (ValueError("bad"), KeyError("x"), KeyboardInterrupt()):
        world = World([error, None])
        need(world.call() is error and world.calls == 1, f"an error that is not Temporary is retried, or replaced: {error!r}")
    world = World(temporary(2))
    need(world.call() == "result" and world.calls == 3, "a Temporary error must be retried")
    need(close(world.sleeps, [0.05, 0.1]), f"the delays must grow, with jitter: random() * min(cap, base * 2**n). They were {world.sleeps}")
    errors = temporary(9)
    world = World(errors)
    need(world.call(attempts=4) is errors[3] and world.calls == 4, "after the attempts, it must raise the last error, and not call more")
    need(len(world.sleeps) == 3, "it sleeps after the last attempt")
    world = World(temporary(9))
    world.call(attempts=1)
    need(world.calls == 1 and not world.sleeps, "attempts=1 must not retry")
    world = World(temporary(9))
    world.call(attempts=10, base=1, cap=4, random=lambda: 1.0)
    need(close(world.sleeps, [1, 2, 4, 4, 4, 4, 4, 4, 4]), f"the delay exceeds cap, or does not reach it: {world.sleeps}")
    world = World(temporary(3))
    world.call(random=lambda: 0.0)
    need(close(world.sleeps, [0, 0, 0]), "the jitter must be full: with random() = 0 there is no delay")
    world = World(temporary(1999))
    need(world.call(attempts=2000) == "result", "with many attempts, base * 2**n overflows")
    world = World(temporary(2, retry_after=3))
    world.call()
    need(close(world.sleeps, [3, 3]), f"it does not respect retry_after: {world.sleeps}")
    world = World(temporary(1, retry_after=60))
    world.call()
    need(close(world.sleeps, [60]), "cap does not reduce retry_after")
    world = World(temporary(1, retry_after=0.01))
    world.call()
    need(close(world.sleeps, [0.05]), "a small retry_after does not reduce the delay")
    errors = temporary(99)
    world = World(errors, duration=0.4)
    result = world.call(attempts=99, base=1, cap=1, deadline=2.0)
    need(result in errors and world.calls == 3 and close(world.sleeps, [0.5, 0.5]),
         f"the deadline counts the time of the operations, and no sleep can reach it: {world.calls} calls, sleeps {world.sleeps}")
    world = World(temporary(5, retry_after=10))
    world.call(deadline=5)
    need(world.calls == 1 and not world.sleeps, "the deadline also limits retry_after")
    world = World(temporary(1, retry_after=5))
    world.call(deadline=5)
    need(world.calls == 1, "a sleep that reaches the deadline exactly is useless")


def check_breaker(tmp: Path) -> None:
    module = load("breaker.py")
    now = [1000.0]

    def make(**options):
        return module.Breaker(**{"failures": 3, "reset": 10.0, "clock": lambda: now[0], **options})

    def attempt(breaker, outcome=None):
        called = []

        def operation():
            called.append(1)
            if isinstance(outcome, BaseException):
                raise outcome
            return outcome

        try:
            return bool(called) or breaker.call(operation), bool(called)
        except BaseException as error:
            return error, bool(called)

    def fail(breaker, count=1):
        for _ in range(count):
            attempt(breaker, RuntimeError("down"))

    def is_open(breaker):
        result, called = attempt(breaker, "ok")
        return isinstance(result, module.Open) and not called

    breaker = make()
    need(attempt(breaker, "ok") == ("ok", True), "closed, it must call and return the result")
    error = RuntimeError("down")
    need(attempt(breaker, error)[0] is error, "closed, it must raise the original error")
    fail(breaker)
    need(attempt(breaker, "ok")[1], "it opens before reaching the number of failures")
    fail(breaker, 2)
    need(attempt(breaker, "ok")[1], "a success must reset the count: they are consecutive failures")
    fail(breaker, 3)
    need(is_open(breaker), "after the failures, it must raise Open without calling")
    now[0] += 9.9
    need(is_open(breaker), "it must remain open during reset seconds")
    now[0] += 0.2
    need(attempt(breaker, "ok") == ("ok", True), "after reset, it must let a probe pass: it never recovers")
    fail(breaker, 2)
    need(attempt(breaker, "ok")[1], "after a good probe, the count must be 0")

    breaker = make()
    fail(breaker, 3)
    now[0] += 10.1
    fail(breaker)
    need(is_open(breaker), "a failed probe must open it again")
    now[0] += 9.9
    need(is_open(breaker), "a failed probe must open it for another complete reset")
    now[0] += 0.2
    need(attempt(breaker, "ok")[1], "after a failed probe, it must probe again later")

    breaker = make()
    for _ in range(5):
        need(isinstance(attempt(breaker, module.ClientError())[0], module.ClientError), "ClientError must be raised, and not count as a failure")
    need(attempt(breaker, "ok")[1], "ClientError opens the breaker")
    fail(breaker, 2)
    attempt(breaker, module.ClientError())
    fail(breaker, 2)
    need(attempt(breaker, "ok")[1], "ClientError counts as a success: it resets the count")
    fail(breaker, 3)
    now[0] += 10.1
    attempt(breaker, module.ClientError())
    need(attempt(breaker, "ok")[1] and attempt(breaker, "ok")[1], "a probe with ClientError must close it")

    breaker = make()
    fail(breaker, 3)
    now[0] += 10.1
    attempt(breaker, KeyboardInterrupt())
    now[0] += 10.1
    need(attempt(breaker, "ok")[1], "a probe interrupted by BaseException leaves it stuck")

    # With threads: an operation that waits for a signal, in each state.
    def slow(breaker, outcome="ok"):
        started, finish = threading.Event(), threading.Event()

        def operation():
            started.set()
            finish.wait(10)
            if isinstance(outcome, BaseException):
                raise outcome
            return outcome

        def body():
            try:
                breaker.call(operation)
            except BaseException:
                pass

        thread = threading.Thread(target=body, daemon=True)
        thread.start()

        def end():
            finish.set()
            thread.join(5)

        return started.wait(1), end

    breaker = make()
    (one, end_one), (two, end_two) = slow(breaker), slow(breaker)
    end_one(), end_two()
    need(one and two, "the operations must run at the same time: do not keep the lock while calling")
    breaker = make()
    fail(breaker, 3)
    now[0] += 10.1
    started, end = slow(breaker)
    others = [is_open(breaker) for _ in range(3)]
    end()
    need(started and all(others), "only one probe at a time: the other calls must get Open")
    need(attempt(breaker, "ok")[1], "after the probe of another thread, it must close")

    breaker = make()
    _, end = slow(breaker)
    fail(breaker, 3)
    end()
    need(is_open(breaker), "a call that began before opening closes it when it ends well")
    breaker = make()
    _, end = slow(breaker, RuntimeError("late"))
    fail(breaker, 3)
    now[0] += 9
    end()
    now[0] += 1.1
    need(attempt(breaker, "ok")[1], "a call that began before opening extends the time when it fails")
    breaker = make()
    _, end = slow(breaker, RuntimeError("late"))
    fail(breaker, 3)
    now[0] += 10.1
    started, end_probe = slow(breaker)
    end()
    end_probe()
    need(started and attempt(breaker, "ok")[1], "a call that began before opening interferes with the probe")

    # Many threads at once, at the moment of the probe.
    for _ in range(30):
        breaker = make()
        fail(breaker, 3)
        now[0] += 10.1
        count, barrier, finish = itertools.count(), threading.Barrier(16), threading.Event()

        def operation():
            next(count)
            finish.wait(5)

        def body(_):
            barrier.wait()
            try:
                breaker.call(operation)
            except module.Open:
                pass

        sys.setswitchinterval(1e-6)
        with ThreadPoolExecutor(16) as pool:
            tasks = [pool.submit(body, n) for n in range(16)]
            # The probe does not end until all the others have tried.
            wait(lambda: sum(t.done() for t in tasks) >= 15, 0.5, 0.002)
            probes = next(count)
            finish.set()
            [t.result() for t in tasks]
        need(probes <= 1, f"{probes} threads probed at the same time")
    sys.setswitchinterval(0.005)


def check_idempotency(tmp: Path) -> None:
    module = load("pay.py")
    server = cluster(tmp)
    server.sql("CREATE TABLE payments (key text PRIMARY KEY, amount integer NOT NULL, charge_id text)")

    class Provider:
        def __init__(self):
            self.lock, self.charges, self.calls, self.busy, self.overlaps = threading.Lock(), [], 0, set(), 0
            self.delay, self.before, self.after = 0.0, 0, 0

        def charge(self, amount, key=None):
            with self.lock:
                self.calls += 1
                if key in self.busy:
                    self.overlaps += 1
                self.busy.add(key)
                if self.before:
                    self.before -= 1
                    self.busy.discard(key)
                    raise ConnectionError("the provider does not answer")
            time.sleep(self.delay)
            with self.lock:
                self.busy.discard(key)
                found = [c for c in self.charges if key is not None and c[0] == key]
                if not found:
                    self.charges.append((key, amount, f"ch_{random.randrange(10**12)}"))
                    found = [self.charges[-1]]
                if self.after:
                    self.after -= 1
                    raise ConnectionError("the answer was lost")
                return found[0][2]

    def pay(provider, key, amount):
        try:
            with server.connect() as connection:
                return module.charge(connection, key, amount, provider)
        except Exception as error:
            return error

    provider = Provider()
    first, second = pay(provider, "a", 10), pay(provider, "a", 10)
    need(isinstance(first, str), f"a payment fails: {first!r}")
    need(first == second and len(provider.charges) == 1, "a retry charges twice, or does not return the same charge")
    need(provider.calls == 1, "a payment already saved calls the provider again")
    need(isinstance(pay(provider, "a", 99), module.Conflict), "the same key with another amount must raise Conflict")
    other = pay(provider, "b", 10)
    need(isinstance(other, str) and other != first, "another key is another payment")

    provider = Provider()
    provider.before = 1
    need(isinstance(pay(provider, "c", 5), ConnectionError), "the error of the provider must be raised")
    need(isinstance(pay(provider, "c", 5), str), "after an error of the provider, the client must be able to retry")
    provider.after = 1
    need(isinstance(pay(provider, "d", 7), ConnectionError), "the error of the provider must be raised")
    need(isinstance(pay(provider, "d", 8), module.Conflict), "with the first attempt unfinished, another amount must raise Conflict: save the intention before calling")
    result = pay(provider, "d", 7)
    charged = [c for c in provider.charges if c[0] == "d"]
    need(len(provider.charges) == 2 and charged and result == charged[0][2], "if the answer is lost after charging, the retry must return that same charge: give your key to the provider")

    provider = Provider()
    provider.delay = 0.2
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda _: pay(provider, "e", 3), range(8)))
    need(len(provider.charges) == 1, "concurrent retries charge more than once")
    need(all(isinstance(r, str) for r in results) and len(set(results)) == 1, f"concurrent retries must return the same charge: {results}")
    need(not provider.overlaps, "the provider is called at the same time with the same key")
    need(provider.calls == 1, "a concurrent retry calls the provider when the payment was already saved")

    provider = Provider()
    provider.delay = 0.2
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda n: pay(provider, "f", 3 + n % 2), range(8)))
    good = {r for r in results if isinstance(r, str)}
    need(len(good) == 1 and len(provider.charges) == 1 and all(isinstance(r, (str, module.Conflict)) for r in results),
         f"concurrent requests with different amounts: one must win and the others raise Conflict: {results}")

    provider = Provider()
    provider.delay = 0.5
    begin = time.monotonic()
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda n: pay(provider, f"g{n}", 1), range(8)))
    need(len(provider.charges) == 8 and time.monotonic() - begin < 2.5, "different keys wait for each other")


# ---------------------------------------------------------------- servers


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def get(port: int, path: str = "/", timeout: float = 15) -> tuple[int, str]:
    """0 if there is no answer, or it is not complete."""
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        connection.request("GET", path)
        response = connection.getresponse()
        return response.status, response.read().decode()
    except (OSError, http.client.HTTPException):
        return 0, ""
    finally:
        connection.close()


def check_shutdown(tmp: Path) -> None:
    def launch():
        port = free_port()
        process = subprocess.Popen([sys.executable, str(folder / "server.py"), str(port)], stderr=subprocess.DEVNULL, start_new_session=True)
        processes.append(process)
        need(wait(lambda: get(port, "/ready")[0] == 200), "the server does not start, or /ready does not answer 200")
        return process, port

    pool = ThreadPoolExecutor(8)

    # Without requests.
    process, port = launch()
    process.send_signal(signal.SIGTERM)
    time.sleep(0.2)
    status = get(port, "/ready")[0]
    need(status == 503, f"/ready must answer 503 right after SIGTERM, and answers {status or 'nothing'}")
    time.sleep(0.4)
    need(get(port, "/work") == (200, "ok\n"), "after SIGTERM it must still serve requests for 1 second")
    try:
        code = process.wait(2.5)
    except subprocess.TimeoutExpired:
        raise Failure("without requests in progress, it must not wait longer than needed") from None
    need(code == 0, f"it must exit with code 0, and it was {code}")

    # With one in progress, and one that arrives during the second of margin.
    process, port = launch()
    one = pool.submit(get, port, "/work?seconds=2.5")
    time.sleep(0.3)
    begin = time.monotonic()
    process.send_signal(signal.SIGTERM)
    time.sleep(0.3)
    process.send_signal(signal.SIGTERM)
    two = pool.submit(get, port, "/work?seconds=2.5")
    time.sleep(1.2)
    need(get(port, "/work", 1)[0] == 0, "after the second of margin, it must stop accepting")
    need(one.result() == (200, "ok\n"), "it cuts the request in progress")
    need(two.result() == (200, "ok\n"), "it cuts the request that arrived during the second of margin")
    try:
        code = process.wait(1.5)
    except subprocess.TimeoutExpired:
        raise Failure("when the last request ends, it must exit") from None
    need(code == 0, f"it must exit with code 0, and it was {code}")

    # One that does not end.
    process, port = launch()
    pool.submit(get, port, "/work?seconds=30", 40)
    time.sleep(0.3)
    begin = time.monotonic()
    process.send_signal(signal.SIGTERM)
    time.sleep(3)
    process.send_signal(signal.SIGTERM)
    try:
        process.wait(4)
    except subprocess.TimeoutExpired:
        raise Failure("with a request that does not end, it must exit 5 seconds after SIGTERM") from None
    need(time.monotonic() - begin > 4.3, "it does not give the requests the 5 seconds")
    pool.shutdown(wait=False)


NGINX = """daemon on; pid nginx.pid; error_log error.log; worker_processes 2;
events { worker_connections 256; }
http {
  access_log off;
  client_body_temp_path tmp; proxy_temp_path tmp; fastcgi_temp_path tmp; uwsgi_temp_path tmp; scgi_temp_path tmp;
  upstream app { include active.conf; }
  server {
    listen 127.0.0.1:%d;
    location / { proxy_pass http://app; proxy_set_header X-Forwarded-For $remote_addr; proxy_next_upstream off; }
  }
}
"""


def check_deploy(tmp: Path) -> None:
    class Version:
        """A version of the application, whose behavior is changed in each case."""

        def __init__(self, color: str):
            self.color, self.ready, self.broken, self.refuses_proxy, self.wrong = color, 0.0, False, False, False
            version = self

            class Handler(BaseHTTPRequestHandler):
                def do_GET(self):
                    proxied = "X-Forwarded-For" in self.headers
                    status, text = 200, "blue" if version.wrong else version.color
                    if self.path == "/health":
                        status = 200 if time.monotonic() >= version.ready else 503
                    elif self.path == "/slow":
                        time.sleep(2)
                    elif version.broken or time.monotonic() < version.ready or (version.refuses_proxy and proxied):
                        status, text = 500, "error"
                    self.send_response(status)
                    self.send_header("Content-Length", str(len(text)))
                    self.end_headers()
                    self.wfile.write(text.encode())

                def log_message(self, *args):
                    pass

            self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
            self.server.daemon_threads = True
            self.port = self.server.server_port
            threading.Thread(target=self.server.serve_forever, daemon=True).start()

    blue, green = Version("blue"), Version("green")
    site, front, dead = tmp / "site", free_port(), free_port()
    (site / "tmp").mkdir(parents=True)
    (site / "nginx.conf").write_text(NGINX % front)
    command = ["nginx", "-p", f"{site}/", "-c", "nginx.conf"]

    def reset():
        for version in (blue, green):
            version.ready, version.broken, version.refuses_proxy, version.wrong = 0.0, False, False, False
        (site / "nginx.conf").write_text(NGINX % front)
        (site / "active.conf").write_text(f"server 127.0.0.1:{blue.port};\n")
        if (site / "nginx.pid").exists():
            subprocess.run([*command, "-s", "quit"], capture_output=True)
            wait(lambda: not (site / "nginx.pid").exists())
        subprocess.run(command, capture_output=True)
        need(wait(lambda: get(front) == (200, "blue")), "the nginx of the verification does not start")

    def switch(color, green_port=green.port, timeout=40):
        """The exit code, and the answers that the clients received meanwhile."""
        answers, stop = [], threading.Event()

        def client():
            while not stop.is_set():
                answers.append(get(front, timeout=5))
                time.sleep(0.005)

        threads = [threading.Thread(target=client) for _ in range(3)]
        [t.start() for t in threads]
        try:
            env = {**os.environ, "SITE": str(site), "BLUE_PORT": str(blue.port), "GREEN_PORT": str(green_port), "FRONT_PORT": str(front)}
            code, output = run("switch.sh", color, env=env, timeout=timeout)
            time.sleep(0.5)
        finally:
            stop.set()
            [t.join() for t in threads]
        return code, answers, output

    def lost(answers):
        return sum(status != 200 for status, _ in answers)

    try:
        reset()
        with ThreadPoolExecutor(4) as pool:
            slow = [pool.submit(get, front, "/slow") for _ in range(4)]
            time.sleep(0.3)
            code, answers, output = switch("green")
            slow = [f.result() for f in slow]
        need(not lost(answers), f"the change loses requests: {lost(answers)} of {len(answers)}")
        need(all(r == (200, "blue") for r in slow), "the change cuts the slow requests in progress")
        need(code == 0 and get(front) == (200, "green"), f"it does not change to green: {output}")
        code, answers, output = switch("blue")
        need(code == 0 and get(front) == (200, "blue") and not lost(answers), f"it does not go back to blue without losing requests: {output}")

        def stays(reason, code, answers, errors=0):
            need(code != 0, f"{reason}: the exit code must be other than 0")
            need(wait(lambda: all(get(front) == (200, "blue") for _ in range(6)), 2), f"{reason}: blue must remain active")
            need(lost(answers) <= errors, f"{reason}: the clients received {lost(answers)} errors")
            need(str(blue.port) in (site / "active.conf").read_text(), f"{reason}: active.conf must keep the previous color")
            # What is on disk is what nginx would load after a restart.
            subprocess.run([*command, "-s", "reload"], capture_output=True)
            time.sleep(0.5)
            need(get(front) == (200, "blue"), f"{reason}: blue must remain active after reloading")

        for color in ("red", "", "blue green", "../blue"):
            reset()
            stays(f"unknown color '{color}'", *switch(color)[:2])
        reset()
        stays("nothing listens on green", *switch("green", dead)[:2])
        reset()
        green.ready = time.monotonic() + 3
        code, answers, output = switch("green")
        need(code == 0 and get(front) == (200, "green"), f"green takes 3 seconds to be ready: it must wait for it: {output}")
        need(not lost(answers), "green takes 3 seconds to be ready: the clients received errors")
        reset()
        green.ready = time.monotonic() + 3600
        stays("green is never ready", *switch("green")[:2])
        reset()
        green.broken = True
        stays("/health works but / fails", *switch("green")[:2])
        reset()
        green.wrong = True
        stays("green runs the wrong version", *switch("green")[:2])
        reset()
        green.refuses_proxy = True
        code, answers, _ = switch("green")
        stays("green only fails through nginx", code, answers, errors=len(answers))
        reset()
        (site / "nginx.conf").write_text((NGINX % front) + "broken {\n")
        code, answers, _ = switch("green")
        (site / "nginx.conf").write_text(NGINX % front)
        stays("the configuration of nginx is not valid", code, answers)
    finally:
        subprocess.run([*command, "-s", "stop"], capture_output=True)


# ---------------------------------------------------------------- backups


SHOP = """CREATE TABLE products (id serial PRIMARY KEY, name text NOT NULL, price int);
INSERT INTO products (name, price) SELECT 'product ' || n, n FROM generate_series(1, 2000) n;
CREATE VIEW cheap AS SELECT * FROM products WHERE price < 10;"""


def snapshot(path: Path) -> dict:
    return {str(p.relative_to(path)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(path.rglob("*")) if p.is_file()}


def check_backup(tmp: Path) -> None:
    server = cluster(tmp)
    server.sql("CREATE DATABASE shop")
    server.sql(SHOP, "shop")
    env = server.env("shop")
    target = tmp / "back ups"
    target.mkdir()
    for other in ("shop-eu-20250101T000000Z.dump", "shop-eu-20250101T000000Z.dump.sha256", "shopping-20250101T000000Z.dump", "notes.txt"):
        (target / other).write_text(other)
    others = snapshot(target)

    def dumps():
        return sorted(p.name for p in target.glob("shop-2*.dump"))

    def fake(body: str) -> dict:
        """A pg_dump that fails in a particular way."""
        bin_ = Path(tempfile.mkdtemp(dir=tmp))
        (bin_ / "pg_dump").write_text(f"#!/usr/bin/env bash\nreal={shutil.which('pg_dump')}\n{body}\n")
        (bin_ / "pg_dump").chmod(0o755)
        return {**env, "PATH": f"{bin_}:{env['PATH']}"}

    old_umask = os.umask(0o022)
    begin = datetime.now(timezone.utc).replace(microsecond=0)
    code, output = run("backup.sh", target, env=env)
    need(code == 0, f"a normal backup fails: {output}")
    names = dumps()
    need(len(names) == 1, f"a backup must leave one file shop-DATE.dump, and there are {names}")
    try:
        stamp = datetime.strptime(names[0], "shop-%Y%m%dT%H%M%SZ.dump").replace(tzinfo=timezone.utc)
    except ValueError:
        raise Failure(f"the name does not follow the contract: {names[0]}") from None
    need(begin <= stamp <= datetime.now(timezone.utc), "the date of the name is not the current one")
    file = target / names[0]
    need(subprocess.run(["pg_restore", "--list", file], capture_output=True).returncode == 0, "pg_restore cannot read the backup")
    check = target / f"{names[0]}.sha256"
    need(check.exists(), "the checksum is missing")
    need(subprocess.run(["sha256sum", "-c", "--strict", check.name], cwd=target, capture_output=True).returncode == 0,
         "sha256sum -c does not work inside the folder")
    for path in (file, check):
        need(path.stat().st_mode & 0o077 == 0, f"others can read {path.name}")
    need(set(snapshot(target)) == {*others, file.name, check.name}, f"there are extra files: {sorted(snapshot(target))}")
    # The time zone of who runs it must not change the name.
    file_bytes = file.read_bytes()
    time.sleep(1.1)
    code, _ = run("backup.sh", target, env={**env, "TZ": "Asia/Tokyo"})
    stamps = [datetime.strptime(n, "shop-%Y%m%dT%H%M%SZ.dump").replace(tzinfo=timezone.utc) for n in dumps()]
    need(all(abs((s - begin).total_seconds()) < 60 for s in stamps), "the date of the name must be UTC")

    def clean(count):
        for path in target.glob("shop-2*"):
            path.unlink()
        for n in range(count):
            path = target / f"shop-2025010{n + 1}T000000Z.dump"
            path.write_bytes(file_bytes)
            (target / f"{path.name}.sha256").write_text(f"{hashlib.sha256(file_bytes).hexdigest()}  {path.name}\n")
            for each in (path, target / f"{path.name}.sha256"):
                each.chmod(0o600)

    # Failures: nothing is added or deleted.
    cases = {
        "the database does not exist": {**env, "PGDATABASE": "nothing"},
        "PostgreSQL does not answer": {**env, "PGHOST": str(tmp)},
        "pg_dump fails halfway": fake('for a; do :; done; "$real" "$@" | head -c 200; echo broken >&2; exit 1'),
        "pg_dump writes nothing, and says that all went well": fake("exit 0"),
        "pg_dump writes garbage, and says that all went well": fake(
            'out=; for a; do case $p in -f|--file) out=$a;; esac; case $a in --file=*) out=${a#*=};; -f?*) out=${a#-f};; esac; p=$a; done\n'
            'if [ "$out" ]; then echo garbage > "$out"; else echo garbage; fi'),
    }
    for reason, values in cases.items():
        clean(4)
        before = snapshot(target)
        code, _ = run("backup.sh", target, env=values)
        need(code != 0, f"{reason}: the exit code must be other than 0")
        after = snapshot(target)
        need(set(before) <= set(after), f"{reason}: it deleted previous backups")
        need(before == after, f"{reason}: it left files: {sorted(set(after) - set(before))}")
    code, _ = run("backup.sh", tmp / "missing", env=env)
    need(code != 0, "if the folder does not exist, the exit code must be other than 0")

    # While it runs, no new .dump.
    clean(0)
    marker = tmp / "dumped"
    process = start("backup.sh", target, env=fake(f'"$real" "$@"; code=$?; sleep 1; touch {marker}; exit $code'))
    while process.poll() is None:
        visible = dumps()
        need(marker.exists() or not visible, "the .dump name appears before the backup is complete")
        time.sleep(0.01)
    need(process.returncode == 0 and len(dumps()) == 1, f"a slow backup fails: {process.stdout.read()}")

    # Retention.
    for count in (2, 3, 6):
        clean(count)
        existing = dumps()
        # The date of the file is not the date of the backup: a copy changes it.
        for number, each in enumerate(existing):
            os.utime(target / each, (2_000_000_000 - number,) * 2)
        code, output = run("backup.sh", target, env=env)
        need(code == 0, f"with {count} previous backups, it fails: {output}")
        new = [n for n in dumps() if n not in existing]
        expected = [*existing, *new][-3:]
        need(len(new) == 1 and dumps() == expected, f"with {count} previous backups it must keep the 3 newest, and it keeps {dumps()}")
        need(sorted(p.name for p in target.glob("shop-2*.sha256")) == [f"{n}.sha256" for n in expected], "the checksums must be deleted with their backups")
    need({k: v for k, v in snapshot(target).items() if k in others} == others, "it changed or deleted files that are not backups of this database")

    # Two in the same second: one can fail, but what one saved is not overwritten.
    clean(0)
    now = datetime.now(timezone.utc)
    taken = [target / (now + timedelta(seconds=n)).strftime("shop-%Y%m%dT%H%M%SZ.dump") for n in range(3)]
    for path in taken:
        path.write_text("another backup")
    run("backup.sh", target, env=env)
    need(all(not p.exists() or p.read_text() == "another backup" for p in taken), "it overwrites an existing backup")
    os.umask(old_umask)


def check_restore(tmp: Path) -> None:
    server = cluster(tmp)
    server.sql("CREATE DATABASE shop")
    server.sql("CREATE ROLE app")
    server.sql(SHOP + "ALTER TABLE products OWNER TO app; CREATE ROLE reader; GRANT SELECT ON products TO reader;", "shop")
    env = server.env()
    files = tmp / "back ups"
    files.mkdir()

    def dump(target, data=None):
        path = files / target
        if data is None:
            subprocess.run(["pg_dump", "-Fc", "-f", path, "shop"], env=env, check=True)
        else:
            path.write_bytes(data)
        Path(f"{path}.sha256").write_text(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {target}\n")
        return path

    good = dump("shop.dump")
    content = good.read_bytes()
    for query in ("DROP OWNED BY reader", "REASSIGN OWNED BY app TO dev"):
        server.sql(query, "shop")
    server.sql("DROP ROLE app")
    server.sql("DROP ROLE reader")

    def databases():
        return {row[0] for row in server.sql("SELECT datname FROM pg_database")}

    def count(database):
        return server.sql("SELECT count(*), (SELECT count(*) FROM cheap) FROM products", database)[0]

    begin = databases()

    def rejected(reason, path, database="copy"):
        code, _ = run("restore.sh", path, database, env=env)
        need(code != 0, f"{reason}: the exit code must be other than 0")
        need(databases() == begin, f"{reason}: the databases changed: {databases() ^ begin}")

    # An existing one, with data that is not in the backup.
    server.sql("INSERT INTO products (name) VALUES ('new')", "shop")
    rejected("the database exists", good, "shop")
    need(count("shop")[0] == 2001, "it destroyed the database that existed")
    server.sql("CREATE DATABASE empty")
    begin = databases()
    rejected("the database exists, empty", good, "empty")
    need(server.sql("SELECT count(*) FROM pg_class WHERE relname = 'products'", "empty") == [(0,)], "it restored over a database that existed")
    rejected("the database exists, and the backup is damaged", dump("bad.dump", b"garbage"), "shop")
    need(count("shop")[0] == 2001, "it destroyed the database that existed")

    damaged = bytearray(content)
    damaged[len(damaged) // 2] ^= 0xFF
    path = dump("damaged.dump")
    path.write_bytes(damaged)
    rejected("a byte changed and the checksum does not match", path)
    path = dump("nosum.dump", content)
    Path(f"{path}.sha256").unlink()
    rejected("there is no checksum", path)
    path = dump("empty-sum.dump", content)
    Path(f"{path}.sha256").write_text("")
    rejected("the checksum is empty", path)
    path = dump("other-sum.dump", b"garbage")
    Path(f"{path}.sha256").write_text(f"{hashlib.sha256(content).hexdigest()}  shop.dump\n")
    rejected("the checksum is of another file", path)
    rejected("the file does not exist", files / "missing.dump")
    rejected("it is not a backup", dump("garbage.dump", b"garbage" * 100))
    rejected("the backup is truncated", dump("short.dump", content[: int(len(content) * 0.7)]))
    # Restores the table, and fails at the end: a constraint that the data does not meet.
    server.sql("ALTER TABLE products ADD CONSTRAINT few CHECK (price < 5) NOT VALID", "shop")
    with server.connect("shop", autocommit=True) as connection:
        connection.execute("UPDATE pg_constraint SET convalidated = true WHERE conname = 'few'")
    path = dump("constraint.dump")
    server.sql("ALTER TABLE products DROP CONSTRAINT few", "shop")
    rejected("an object of the backup fails", path)

    for database in ("copy", "Copy-2 b"):
        code, output = run("restore.sh", good, database, env=env)
        need(code == 0, f"a good backup is not restored in '{database}': {output}")
        need(databases() == begin | {database}, f"it must create only '{database}', and there are {databases()}")
        need(count(database) == (2000, 9), "the restored data is not complete")
        need(server.sql("SELECT tableowner FROM pg_tables WHERE tablename = 'products'", database) == [("dev",)], "the owner must be who restores")
        server.sql(f'DROP DATABASE "{database}"')
    # From another folder, with a relative path.
    code, output = run("restore.sh", "shop.dump", "copy", env=env, cwd=files)
    need(code == 0, f"it does not work with a relative path: {output}")
    need(snapshot(files)["shop.dump"] == hashlib.sha256(content).hexdigest(), "the backup must not change")


def check_archive(tmp: Path) -> None:
    target, source = tmp / "arch ive", tmp / "wal"
    target.mkdir()
    source.mkdir()
    segment = source / "000000010000000000000001"

    def content(size=16 * 1024 * 1024):
        data = os.urandom(size)
        segment.write_bytes(data)
        return data

    def archive(archived=segment.name, **options):
        return run("archive.sh", segment, archived, target, **options)

    stored = target / segment.name
    data = content()
    need(archive()[0] == 0 and stored.read_bytes() == data, "a normal segment is not archived")
    need(archive()[0] == 0 and stored.read_bytes() == data, "if it is already archived and identical, the exit code must be 0")
    content()
    need(archive()[0] != 0, "if there is another different segment, the exit code must be other than 0")
    need(stored.read_bytes() == data, "it overwrites an archived segment")
    need([p.name for p in target.iterdir()] == [segment.name], f"there are extra files: {[p.name for p in target.iterdir()]}")
    # Same size and same date, but different content.
    segment.write_bytes(data[:-1] + bytes([data[-1] ^ 1]))
    os.utime(segment, ns=(stored.stat().st_atime_ns, stored.stat().st_mtime_ns))
    need(archive()[0] != 0 and stored.read_bytes() == data, "it only compares size or date: a different segment is accepted as identical")
    stored.unlink()

    def limit():
        resource.setrlimit(resource.RLIMIT_FSIZE, (1024 * 1024, 1024 * 1024))

    data = content()
    code, _ = archive(preexec_fn=limit)
    need(code != 0, "with the disk full, the exit code must be other than 0: PostgreSQL would delete the segment")
    need(not stored.exists(), "with the disk full, an incomplete segment remains")
    need(archive()[0] == 0 and stored.read_bytes() == data, "after a failed attempt, the next one must work")
    stored.unlink()

    # Killed while copying.
    # From another file system, where the copy cannot be instantaneous.
    ordinary = segment
    leftovers.append(Path(tempfile.mkdtemp(dir="/dev/shm")))
    segment = leftovers[0] / ordinary.name
    data = content(160 * 1024 * 1024)
    killed = 0
    for _ in range(8):
        process = start("archive.sh", segment, segment.name, target)
        while process.poll() is None:
            # The folder changes while it is examined.
            try:
                if any(p.stat().st_size > 0 for p in target.iterdir()):
                    kill(process)
                    killed += process.returncode < 0
            except FileNotFoundError:
                pass
        need(not stored.exists() or stored.stat().st_size == len(data), "killed while copying, an incomplete segment remains")
        stored.unlink(missing_ok=True)
    shutil.copy(segment, ordinary)
    shutil.rmtree(segment.parent)
    segment = ordinary
    need(killed, "the verification could not interrupt the copy")
    need(archive()[0] == 0 and stored.read_bytes() == data, "after being killed, the next attempt must work")
    missing = source / "missing"
    code, _ = run("archive.sh", missing, "missing", target)
    need(code != 0 and not (target / "missing").exists(), "if the segment does not exist, the exit code must be other than 0")
    code, _ = run("archive.sh", segment, "x", tmp / "nothing")
    need(code != 0 and not (tmp / "nothing").exists(), "if the folder does not exist (a disk that is not mounted), it must fail, not create it")

    real = tmp / "real"
    real.mkdir()
    server = cluster(tmp, f"-c archive_mode=on -c \"archive_command=bash '{folder}/archive.sh' %p %f '{real}'\"")
    server.sql("CREATE TABLE t AS SELECT generate_series(1, 1000) n")
    last = server.sql("SELECT pg_walfile_name(pg_current_wal_lsn())")[0][0]
    server.sql("SELECT pg_switch_wal()")
    need(wait(lambda: (real / last).exists(), 15), "PostgreSQL cannot archive with it")


def scenario(path: Path) -> tuple[Path, Path, str]:
    """A backup, good changes, the time, and then the disaster. The paths have spaces."""
    base, wal, data = path / "base", path / "arch ive", path / "origin"
    wal.mkdir(parents=True)
    server = Cluster(data)
    # Atomic: a segment that is half copied never has its final name.
    (data / "archive.sh").write_text('test ! -e "$2" && cp "$1" "$2.tmp" && mv "$2.tmp" "$2"\n')
    with (data / "postgresql.conf").open("a") as file:
        file.write(f"archive_mode = on\narchive_command = 'sh \"{data}/archive.sh\" \"%p\" \"{wal}/%f\"'\nmax_wal_senders = 4\n")
    need(server.start(), "the PostgreSQL of the verification does not start")
    server.sql("CREATE TABLE orders (id int PRIMARY KEY, state text)")
    server.sql("INSERT INTO orders SELECT n, 'old' FROM generate_series(1, 500) n")
    subprocess.run(["pg_basebackup", "-D", base, "-X", "none", "-c", "fast"], env=server.env(), check=True, capture_output=True)
    server.sql("INSERT INTO orders SELECT n, 'recent' FROM generate_series(501, 800) n")
    server.sql("SELECT pg_switch_wal()")
    server.sql("INSERT INTO orders SELECT n, 'last' FROM generate_series(801, 850) n")
    time.sleep(0.3)
    moment = server.sql("SELECT clock_timestamp()::text")[0][0]
    time.sleep(0.3)
    server.sql("DELETE FROM orders")
    server.sql("INSERT INTO orders VALUES (9999, 'after')")
    last = server.sql("SELECT pg_walfile_name(pg_current_wal_lsn())")[0][0]
    server.sql("SELECT pg_switch_wal()")
    # The server confirms it, so the immediate stop never cuts a copy.
    need(wait(lambda: server.sql(f"SELECT last_archived_wal >= '{last}' FROM pg_stat_archiver") == [(True,)], 15),
         "the WAL of the verification was not archived")
    server.stop()
    # The origin is lost, with its archive command: the archive must be read directly.
    (data / "archive.sh").unlink()
    # What the copy would do when starting: write in the original archive.
    text = (base / "postgresql.conf").read_text()
    (base / "postgresql.conf").write_text(text.replace(f'sh "{data}/archive.sh" "%p" "{wal}/%f"', f'cp "%p" "{wal}/%f"'))
    return base, wal, moment


def prepare_pitr() -> None:
    practice = folder / "practice"
    practice.mkdir()
    base, wal, moment = scenario(practice)
    # Some process can still be ending.
    need(wait(lambda: shutil.rmtree(practice / "origin", ignore_errors=True) or not (practice / "origin").exists(), 10, 0.2),
         "the origin of the case cannot be removed")
    (practice / "TIME").write_text(moment + "\n")


def check_pitr(tmp: Path) -> None:
    base, wal, moment = scenario(tmp)
    before = snapshot(base), snapshot(wal)

    def unchanged():
        need(snapshot(base) == before[0], "it changes the base backup")
        need(snapshot(wal) == before[1], "the original archive changes: the recovered server must not archive there")

    occupied = tmp / "occupied"
    occupied.mkdir()
    (occupied / "PG_VERSION").write_text("17\n")
    code, _ = run("recover.sh", base, wal, moment, occupied)
    need(code != 0 and [p.name for p in occupied.iterdir()] == ["PG_VERSION"], "TARGET has data: it must fail without touching it")

    for number, exists in enumerate((False, True)):
        target = tmp / f"tar get {number}"
        if exists:
            target.mkdir(mode=0o755)
        code, output = run("recover.sh", base, wal, moment, target, umask=0o022)
        need(code == 0, f"recover.sh fails: {output}")
        need(not (target / "postmaster.pid").exists(), "the server must be left stopped")
        server = Cluster(target, create=False)
        started = server.start()
        log = (server.socket / "log").read_text()[-600:] if (server.socket / "log").exists() else ""
        need(started, f"the recovered server does not start: {log}")
        opened = wait(lambda: server.sql("SELECT pg_is_in_recovery()") == [(False,)], 15)
        rows = dict(server.sql("SELECT state, count(*) FROM orders GROUP BY state"))
        need("after" not in rows and rows, f"it recovered beyond the time: the disaster is included. There is {rows}")
        need(rows == {"old": 500, "recent": 300, "last": 50}, f"it must have everything until the time, and there is {rows}")
        need(opened, "the recovered server does not accept writes: recovery_target_action")
        server.sql("INSERT INTO orders VALUES (1000000, 'new')")
        server.sql("SELECT pg_switch_wal()")
        server.sql("CHECKPOINT")
        time.sleep(1.5)
        unchanged()
        # A normal restart does not repeat the recovery.
        server.stop()
        need(server.start(), "the recovered server does not start a second time")
        need(server.sql("SELECT count(*) FROM orders") == [(851,)], "after a restart, what was written is lost")
        server.stop()

    # The WAL does not reach the time.
    for name_ in sorted(before[1])[-1:]:
        (wal / name_).unlink()
    target = tmp / "short"
    code, _ = run("recover.sh", base, wal, moment, target)
    if code == 0:
        server = Cluster(target, create=False)
        need(not (server.start() and wait(lambda: server.sql("SELECT pg_is_in_recovery()") == [(False,)], 3)),
             "the WAL does not reach the time, and the server opens anyway with less data")


# ---------------------------------------------------------------- database


def check_locks(tmp: Path) -> None:
    server = cluster(tmp)
    server.sql("CREATE TABLE a (id int PRIMARY KEY, n int); INSERT INTO a SELECT g, 0 FROM generate_series(1, 20) g")
    server.sql("CREATE DATABASE other")
    threads, connections, names = [], [], {}

    def session(application):
        connection = server.connect(application_name=application)
        connections.append(connection)
        names[pid(connection)] = application
        return connection

    def pid(connection):
        return connection.info.backend_pid

    def background(connection, query):
        def body():
            try:
                connection.execute(query)
            except psycopg.Error:
                pass

        thread = threading.Thread(target=body, daemon=True)
        thread.start()
        threads.append(thread)

    def lock(connection, row):
        connection.execute(f"UPDATE a SET n = 1 WHERE id = {row}")

    culprit = session("culprit")
    lock(culprit, 1)
    chain_one, chain_two = session("chain 1"), session("chain 2")
    lock(chain_one, 2)
    background(chain_one, "UPDATE a SET n = 2 WHERE id = 1")
    background(chain_two, "UPDATE a SET n = 3 WHERE id = 2")
    # It has a long transaction, but it has just worked.
    recent = session("recent")
    lock(recent, 3)
    waits_recent = session("waits for recent")
    background(waits_recent, "UPDATE a SET n = 2 WHERE id = 3")
    working = session("working")
    lock(working, 4)
    background(working, "SELECT pg_sleep(60)")
    waits_working = session("waits for working")
    background(waits_working, "UPDATE a SET n = 2 WHERE id = 4")
    idle = session("idle without blocking")
    lock(idle, 5)
    plain = session("idle")
    plain.autocommit = True
    plain.execute("SELECT 1")
    # Blocked by a lock of the whole table, not by a row.
    culprit_table = session("culprit of a table")
    server.sql("CREATE TABLE b (id int)")
    culprit_table.execute("SELECT * FROM b")
    waits_table = session("waits for a table")
    background(waits_table, "LOCK TABLE b")
    time.sleep(3.3)
    recent.execute("SELECT 1")

    # The pid of a connection cannot be asked once it is terminated.
    pids = {c: pid(c) for c in connections}
    code, output = run("unblock.sh", 600, env=server.env())
    alive = {row[0] for row in server.sql("SELECT pid FROM pg_stat_activity")}
    need(all(p in alive for p in pids.values()), "with 600 seconds nobody has been idle that long: it must not terminate anyone")
    need(code == 0 and not output.strip(), f"if there is nobody to terminate, it must print nothing and exit with 0: {output}")
    recent.execute("SELECT 1")
    code, output = run("unblock.sh", 3, env=server.env())
    time.sleep(0.3)
    alive = {row[0] for row in server.sql("SELECT pid FROM pg_stat_activity")}
    need(code == 0, f"unblock.sh fails: {output}")
    for connection in connections:
        guilty = connection in (culprit, culprit_table)
        need(guilty or pids[connection] in alive, f"it terminated a session that is not at fault: {names[pids[connection]]}")
    need(pids[culprit] not in alive, "the session that blocks the others is still there")
    need(pids[culprit_table] not in alive, "the session that blocks a whole table is still there")
    need(sorted(output.split()) == sorted(str(pids[c]) for c in (culprit, culprit_table)), f"it must print the pid of each one, and prints: {output!r}")
    for value in ("x", "", "-1", "0); DROP TABLE a; --", "1 OR true"):
        code, _ = run("unblock.sh", value, env=server.env())
        need(code != 0, f"an invalid number of seconds must be rejected: '{value}'")
    need(server.sql("SELECT count(*) FROM a") == [(20,)], "SQL injection in the seconds")
    code, _ = run("unblock.sh", 3, env={**server.env(), "PGHOST": str(tmp)})
    need(code != 0, "if PostgreSQL does not answer, the exit code must be other than 0")


CUSTOMERS = """
CREATE FUNCTION make_key(email text) RETURNS text LANGUAGE plpgsql IMMUTABLE AS
  $$ BEGIN PERFORM pg_sleep(0.001); RETURN lower(btrim(email)); END $$;
CREATE FUNCTION valid_key(key text) RETURNS boolean LANGUAGE plpgsql IMMUTABLE AS
  $$ BEGIN PERFORM pg_sleep(0.001); RETURN key = lower(key); END $$;
CREATE FUNCTION reverse_key(key text) RETURNS text LANGUAGE plpgsql IMMUTABLE AS
  $$ BEGIN PERFORM pg_sleep(0.001); RETURN reverse(key); END $$;
CREATE TABLE customers (id serial PRIMARY KEY, email text NOT NULL);
INSERT INTO customers (email) SELECT ' User' || n || '@Example.com' FROM generate_series(1, 3000) n;
"""
INDEX = "SELECT indisvalid FROM pg_index WHERE indexrelid = to_regclass('customers_email_key_idx')"


def check_migration(tmp: Path) -> None:
    server = cluster(tmp)

    def database(new: str) -> dict:
        server.sql(f"CREATE DATABASE {new}")
        server.sql(CUSTOMERS, new)
        return server.env(new)

    def final(new: str, moment: str) -> None:
        columns = server.sql("SELECT 1 FROM information_schema.columns WHERE table_name = 'customers' AND column_name = 'email_key'", new)
        need(columns, f"{moment}: the column is missing")
        bad = server.sql("SELECT count(*) FROM customers WHERE email_key IS DISTINCT FROM lower(btrim(email))", new)[0][0]
        need(bad == 0, f"{moment}: {bad} rows have a wrong email_key")
        constraint = server.sql("SELECT convalidated, pg_get_constraintdef(oid) FROM pg_constraint WHERE conname = 'customers_email_key_check'", new)
        need(constraint, f"{moment}: the constraint is missing")
        need(constraint[0][0], f"{moment}: the constraint is not validated")
        need("IS NOT NULL" in constraint[0][1] and "valid_key" in constraint[0][1], f"{moment}: the constraint is another one")
        index = server.sql(INDEX, new)
        need(index, f"{moment}: the index is missing")
        need(index == [(True,)], f"{moment}: the index exists but it is not valid, so nobody uses it")
        definition = server.sql("SELECT pg_get_indexdef('customers_email_key_idx'::regclass)", new)[0][0]
        need(definition.endswith("ON public.customers USING btree (reverse_key(email_key))"), f"{moment}: the index is another one")

    env = database("live")
    stop, waits, errors = threading.Event(), [0.0, ""], []

    def client(kind: int) -> None:
        rnd = random.Random(kind)
        with server.connect("live", autocommit=True) as connection:
            while not stop.is_set():
                row = rnd.randrange(1, 3001)
                query = [f"UPDATE customers SET email = ' Changed{rnd.randrange(10**9)}@X.com' WHERE id = {row}",
                         f"INSERT INTO customers (email) VALUES ('New{rnd.randrange(10**9)}@X.com ')",
                         f"SELECT email FROM customers WHERE id = {row}"][kind]
                begin = time.monotonic()
                try:
                    connection.execute(query)
                except psycopg.Error as error:
                    errors.append(str(error))
                if time.monotonic() - begin > waits[0]:
                    waits[:] = [time.monotonic() - begin, query.split(" WHERE")[0].split(" VALUES")[0]]
                # A sleep, so that the machine is not saturated.
                time.sleep(0.03)

    def reader() -> None:
        # Reads, and takes 4 seconds to end: a report, or someone who forgot a transaction.
        while not stop.is_set():
            with server.connect("live") as connection:
                connection.execute("SELECT count(*) FROM customers")
                stop.wait(4)
            stop.wait(2)

    threads = [threading.Thread(target=client, args=(n,), daemon=True) for n in range(3)] + [threading.Thread(target=reader, daemon=True)]
    [t.start() for t in threads]
    time.sleep(0.5)
    try:
        code, output = run("migrate.sh", env=env, timeout=150)
    finally:
        time.sleep(0.5)
        stop.set()
        [t.join(20) for t in threads]
    need(waits[0] < 1.5, f"the application waited {waits[0]:.1f} seconds for a query: {waits[1]}")
    need(not errors, f"the application received errors: {errors[:1]}")
    need(code == 0, f"migrate.sh fails: {output[-400:]}")
    final("live", "after migrating")
    server.sql("INSERT INTO customers (email) VALUES (' Later@X.com')", "live")
    server.sql("UPDATE customers SET email = 'Other@X.com' WHERE id = 1", "live")
    final("live", "with changes after migrating")
    code, output = run("migrate.sh", env=env, timeout=150)
    need(code == 0, f"it cannot be repeated: {output[-400:]}")
    final("live", "after repeating it")

    # Interrupted in different moments.
    moments = {
        "halfway through the rows": "SELECT count(*) FILTER (WHERE email_key IS NOT NULL) BETWEEN 1 AND count(*) - 1 FROM customers",
        "with the index half built": "SELECT NOT indisvalid FROM pg_index WHERE indexrelid = to_regclass('customers_email_key_idx')",
        "with the constraint not validated": "SELECT NOT convalidated FROM pg_constraint WHERE conname = 'customers_email_key_check'",
    }
    for number, (moment, query) in enumerate(moments.items()):
        new = f"cut{number}"
        env = database(new)
        process = start("migrate.sh", env=env)
        reached = False
        with server.connect(new, autocommit=True) as connection:
            while process.poll() is None:
                try:
                    reached = connection.execute(query).fetchall() == [(True,)]
                except psycopg.errors.UndefinedColumn:
                    reached = False
                if reached:
                    kill(process)
                    break
                time.sleep(0.01)
            # The server continues working after its client dies.
            connection.execute("SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = %s AND pid <> pg_backend_pid()", (new,))
            wait(lambda: connection.execute("SELECT count(*) FROM pg_stat_activity WHERE datname = %s", (new,)).fetchone() == (1,), 5)
        need(reached or process.returncode == 0, f"migrate.sh fails: {process.stdout.read()[-300:]}")
        code, output = run("migrate.sh", env=env, timeout=150)
        need(code == 0, f"interrupted {moment}, it cannot continue: {output[-400:]}")
        final(new, f"interrupted {moment}")

    # Something that it cannot solve: the exit code must say it.
    env = database("impossible")
    code, _ = run("migrate.sh", env={**env, "PGDATABASE": "nothing"})
    need(code != 0, "if the database does not exist, the exit code must be other than 0")
    server.sql("CREATE OR REPLACE FUNCTION valid_key(key text) RETURNS boolean LANGUAGE sql IMMUTABLE AS 'SELECT key <> ''user7@example.com'''", "impossible")
    code, _ = run("migrate.sh", env=env, timeout=150)
    need(code != 0, "if a row does not meet the constraint, the exit code must be other than 0")


def clean() -> None:
    for item in processes:
        if item.poll() is None:
            kill(item)
    for item in servers:
        item.stop()
        shutil.rmtree(item.socket, ignore_errors=True)
    for item in leftovers:
        shutil.rmtree(item, ignore_errors=True)


def too_long(*_) -> None:
    raise Failure("the verification did not end: the solution is in an endless loop, or waiting")


def main() -> None:
    signal.signal(signal.SIGALRM, too_long)
    signal.alarm(420)
    if len(sys.argv) > 3:
        prepare = globals().get(f"prepare_{name}")
        if prepare:
            prepare()
        return
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        try:
            globals()[f"check_{name}"](Path(tmp))
        except Failure as error:
            sys.exit(f"error: {error}")
        except (OSError, subprocess.SubprocessError, psycopg.Error, AttributeError, TypeError) as error:
            sys.exit(f"error: {error!r}")
        finally:
            # What still runs could write in the folder while it is deleted.
            clean()
    print("Correct")


try:
    main()
    code = 0
except SystemExit as error:
    if isinstance(error.code, str):
        print(error.code, file=sys.stderr)
    code = 1 if error.code else 0
finally:
    clean()
sys.stdout.flush()
# Threads that a solution left behind must not prevent it from ending.
os._exit(code)
