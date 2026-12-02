#!/usr/bin/env bash
# shellcheck disable=SC2016 # the commands are expanded inside the container
set -euo pipefail
# shellcheck source=labs/common.sh
source "$(dirname "${BASH_SOURCE[0]}")/../common.sh"
# shellcheck source=labs/separate.sh
source "$LAB_DIR/../separate.sh"

TEMPLATES=$LAB_DIR/../../templates/operations
# The content of a file, to write it inside of the container.
put() { printf 'cat > %s <<"END_OF_FILE"\n%s\nEND_OF_FILE\n' "$1" "$2"; }
# A variation of a solution, replacing text. If it changes nothing, it is an error of this test.
vary() {
  local text=$1 result
  shift
  while (($#)); do
    result=${text//"$1"/"$2"}
    [[ $result != "$text" ]] || { echo "a variation changes nothing: $1" >&2; return 1; }
    text=$result
    shift 2
  done
  echo "$text"
}
# Variations of the solution of the current exercise, that must be detected:
# m <description> <reason> <text> <replacement> [<text> <replacement>...]
m() {
  local description=$1 reason=$2 text
  shift 2
  if text=$(vary "$SOLUTION" "$@"); then
    bad "$description" "$NAME" "$reason" "$(put "$FILE" "$text")"
  else
    report fail "$NAME: $description" "the variation changes nothing"
  fi
}
# exercise <name> <file> <solution> <reason of the initial failure>
exercise() {
  NAME=$1 FILE=$2 SOLUTION=$3
  solve "$NAME" "$4" "$(put "$FILE" "$SOLUTION")"
}
offline() { ! timeout 3 docker exec "$(stack ps -q client)" bash -c '</dev/tcp/1.1.1.1/443' 2>/dev/null; }

check "the practice server is ready" run 'psql -Atc "SELECT 1"'
check "there is no internet access" offline
check "every exercise appears in the list" run '(($(exercise list | wc -l) == 12))'
refuse "an unknown exercise is rejected" "unknown exercise" run "exercise start ../etc"

# ---- incident
INCIDENT='import csv, json
from datetime import datetime, timedelta, timezone

slo = json.load(open("slo.json"))
parse = lambda t: datetime.fromisoformat(t).astimezone(timezone.utc)
text = lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ")
rows = [(parse(r["minute"]), int(r["total"]), int(r["errors"])) for r in csv.DictReader(open("requests.csv"))]
bad = [errors / total > 0.01 for _, total, errors in rows]
first = next(i for i in range(len(bad)) if all(bad[i:i + 5]))
last = next(i for i in range(first, len(bad)) if not bad[i])
start, end = rows[first][0], rows[last][0]
events = sorted((parse(e["time"]), e["type"], e["id"]) for e in map(json.loads, open("events.jsonl")) if e["service"] == slo["service"])
detected = next((t for t, kind, _ in events if kind == "page" and start <= t < end), start)
failed = sum(errors for _, _, errors in rows[first:last])
json.dump({
    "start": text(start), "end": text(end), "detected": text(detected),
    "cause": [i for t, kind, i in events if kind in ("deploy", "config", "flag") and t < start][-1],
    "mitigation": ([""] + [i for t, kind, i in events if kind in ("rollback", "config", "flag") and t < end])[-1],
    "failed": failed,
    "minutes_to_detect": (detected - start).seconds // 60, "minutes_to_end": (end - start).seconds // 60,
    "budget_percent": round(100 * failed / (slo["requests"] * (1 - slo["objective"])), 1),
}, open("report.json", "w"))'
NAME=incident
solve incident "start is not correct" "$(put solve.py "$INCIDENT")
python3 -I solve.py"
wrong() {
  bad "$1" incident "$2" "$(put solve.py "$(vary "$INCIDENT" "$3" "$4")")
python3 -I solve.py"
}
wrong "the isolated spike" "start is not correct" 'all(bad[i:i + 5])' 'bad[i]'
wrong "the threshold of another SLO" "is not correct" '> 0.01' '> 0.005'
wrong "a page before the incident" "detected is not correct" 'start <= t < end' 't < end'
wrong "ignoring the time zone" "is not correct" 'fromisoformat(t).astimezone' 'fromisoformat(t).replace(tzinfo=None).astimezone'
wrong "the change of another service" "is not correct" 'if e["service"] == slo["service"]' 'if True'
wrong "a change after the start" "cause is not correct" '"flag") and t < start' '"flag") and t < end'
wrong "an action that changed nothing" "mitigation is not correct" '("rollback", "config", "flag")' '("config", "flag")'
wrong "the complete period" "failed is not correct" 'rows[first:last])' 'rows)'
wrong "the budget of those four hours" "budget_percent is not correct" '(slo["requests"] *' '(sum(t for _, t, _ in rows) *'
bad "an invalid file" incident "not valid" 'echo "{" > report.json'
bad "a list" incident "must be an object" 'echo "[]" > report.json'

# ---- retry
exercise retry retry.py "$(<"$TEMPLATES/retry.py")" "retried, or replaced"
m "retrying any error" "is not Temporary" 'except Temporary as' 'except Exception as' 'error.retry_after is not None' 'getattr(error, "retry_after", None) is not None'
m "without jitter" "with jitter" 'random() * min' 'min'
m "half of the jitter" "with jitter" 'random() * min' '(0.5 + random() / 2) * min'
m "a linear delay" "delays must grow" '2 ** min(attempt, 60)' 'attempt'
m "without cap" "exceeds cap" 'min(cap, base * 2 ** min(attempt, 60))' 'base * 2 ** min(attempt, 60)'
m "an exponent that overflows" "error" 'min(attempt, 60)' '(attempt * 1.0)'
m "ignoring Retry-After" "retry_after" 'delay = max(delay, error.retry_after)' 'pass'
m "a Retry-After that shortens the delay" "small retry_after" 'max(delay, error.retry_after)' 'error.retry_after'
m "a Retry-After cut by the cap" "cap does not reduce" 'max(delay, error.retry_after)' 'min(cap, max(delay, error.retry_after))'
m "one attempt too many" "last error" 'range(attempts)' 'range(attempts + 1)' 'attempt == attempts - 1' 'attempt == attempts'
m "sleeping after the last attempt" "after the last attempt" 'if attempt == attempts - 1:' 'if attempt == attempts - 1:
                sleep(0.1)'
m "a deadline that only looks at the past" "deadline" 'clock() + delay >= begin + deadline' 'clock() >= begin + deadline'
m "a deadline that ignores the operations" "deadline" 'clock() + delay >= begin + deadline' 'delay >= deadline'
m "a sleep that reaches the deadline" "exactly" '>= begin' '> begin'
m "an endless retry" "last error" 'range(attempts)' 'range(10**9)' 'attempt == attempts - 1' 'False'

# ---- breaker
exercise breaker breaker.py "$(<"$TEMPLATES/breaker.py")" "never recovers"
m "counting ClientError" "ClientError" 'except ClientError:
            good = True' 'except ClientError:'
m "without resetting the count" "consecutive failures" 'self.count, self.opened = 0, None' 'self.opened = None'
m "a probe that needs several failures" "failed probe must open" 'if self.probing or self.count >= self.failures' 'if self.count % self.failures == 0'
m "a failed probe that does not wait again" "a failed probe must" 'self.opened = self.clock()' 'self.opened = self.opened or self.clock()'
m "several probes" "one probe at a time" 'if self.probing or self.clock()' 'if self.clock()'
m "a count that is kept after the probe" "must be 0" 'self.count, self.opened = 0, None' 'self.count, self.opened = (self.failures - 1 if self.probing else 0), None'
m "a lock while calling" "at the same time" '            result = operation()' '            with self.lock: result = operation()'
m "late results" "began before opening" 'if generation != self.generation' 'if False'
m "late failures only" "closes it when it ends well" 'if generation != self.generation' 'if not good and generation != self.generation'
m "late successes only" "began before opening" 'if generation != self.generation' 'if good and generation != self.generation'
m "a probe interrupted" "stuck" '            self._finish(generation, good)' '            if not isinstance(__import__("sys").exc_info()[1], KeyboardInterrupt): self._finish(generation, good)'
m "a check without lock" "probed at the same time" '        with self.lock:
            if self.opened' '        if True:
            if self.opened' '                self.probing = True' '                time.sleep(0.001)
                self.probing = True'

# ---- idempotency
PAY='class Conflict(Exception):
    pass


def charge(connection, key, amount, provider):
    # The intention, committed before calling: it survives what may happen later.
    connection.execute("INSERT INTO payments VALUES (%s, %s) ON CONFLICT DO NOTHING", (key, amount))
    connection.commit()
    with connection.transaction():
        saved, charge_id = connection.execute("SELECT amount, charge_id FROM payments WHERE key = %s FOR UPDATE", (key,)).fetchone()
        if saved != amount:
            raise Conflict
        if charge_id is None:
            charge_id = provider.charge(amount, key)
            connection.execute("UPDATE payments SET charge_id = %s WHERE key = %s", (charge_id, key))
    return charge_id'
exercise idempotency pay.py "$PAY" "charges twice"
m "a provider without key" "return that same charge" 'charge(amount, key)' 'charge(amount, None)'
m "no check of the amount" "must raise Conflict" 'if saved != amount' 'if False'
m "an intention that is not saved" "save the intention" '    connection.commit()
' '' '    with connection.transaction():' '    if True:'
m "no lock" "same key" ' FOR UPDATE' ''
m "a lock for all" "wait for each other" '    with connection.transaction():' '    with connection.transaction():
        connection.execute("LOCK TABLE payments IN EXCLUSIVE MODE")'
m "calling again once saved" "calls the provider again" 'if charge_id is None' 'if True'
m "an insertion that fails with the key" "charges twice" ' ON CONFLICT DO NOTHING' ''
m "a result that is not saved" "calls the provider again" 'SET charge_id = %s' 'SET charge_id = NULLIF(%s, %s)' '(charge_id, key))' '(charge_id, charge_id, key))'
m "an error of the provider that is hidden" "must be raised" 'charge_id = provider.charge(amount, key)' 'try: charge_id = provider.charge(amount, key)
            except ConnectionError: return "pending"'

# ---- shutdown
SERVER='import os, signal, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

stopping = threading.Event()
began = 0.0

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/work":
            time.sleep(float(parse_qs(url.query).get("seconds", ["0"])[0]))
        self.send_response(503 if url.path == "/ready" and stopping.is_set() else 200)
        self.end_headers()
        self.wfile.write(b"ok\n")

    def log_message(self, *args):
        pass

class Server(ThreadingHTTPServer):
    daemon_threads = False

def stop(*args):
    global began
    if not stopping.is_set():
        began = time.monotonic()
        stopping.set()

signal.signal(signal.SIGTERM, stop)
server = Server(("127.0.0.1", int(sys.argv[1])), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
while not stopping.wait(0.1):
    pass
time.sleep(1)
def limit():
    time.sleep(max(0, began + 5 - time.monotonic()))
    os._exit(1)
threading.Thread(target=limit, daemon=True).start()
server.shutdown()
server.socket.close()
server.server_close()
os._exit(0)'
exercise shutdown server.py "$SERVER" "right after SIGTERM"
m "always ready" "must answer 503" ' and stopping.is_set()' ' and False'
m "no margin" "for 1 second" '
time.sleep(1)
' '
time.sleep(0.3)
'
m "a margin too long" "longer than needed" '
time.sleep(1)
' '
time.sleep(4)
'
m "cutting what is in progress" "cuts the request" 'server.server_close()' 'pass'
m "another exit code" "code 0" 'os._exit(0)' 'os._exit(3)'
m "no limit" "5 seconds after" 'began + 5' 'began + 60'
m "a limit too short" "cuts the request" 'began + 5' 'began + 2'
m "a SIGTERM that restarts the count" "5 seconds after" 'if not stopping.is_set():' 'if True:' 'time.sleep(max(0, began + 5 - time.monotonic()))' 'while time.monotonic() < began + 5: time.sleep(0.05)'
m "accepting until the end" "stop accepting" 'server.shutdown()
server.socket.close()' 'while threading.active_count() > 3: time.sleep(0.05)'

# ---- deploy
exercise deploy switch.sh "$(<"$TEMPLATES/switch.sh")" "loses requests"
m "stopping nginx" "loses requests" 'nginx_ -s reload || rollback "nginx does not reload"' 'nginx_ -s stop; sleep 0.5; nginx_'
m "cutting what is in progress" "slow requests" 'nginx_ -s reload || rollback "nginx does not reload"' 'nginx_ -s reload; sleep 0.3; pkill -KILL -f "worker process is shutting down" || true'
m "any color" "unknown color" '*) echo "usage: switch.sh blue|green" >&2; exit 2 ;;' '*) port=$GREEN_PORT; color=green ;;'
m "no waiting" "3 seconds to be ready" 'i < 20' 'i < 1'
m "no health check" "3 seconds to be ready" 'healthy && break' 'break'
m "no check before sending traffic" "the clients received" '[[ $(answer "$port") == "$color" ]] ||' 'true ||'
m "any answer is good" "wrong version" '[[ $(answer "$port") == "$color" ]]' 'answer "$port"' 'if [[ $(answer "$FRONT_PORT") == "$color" ]]' 'if answer "$FRONT_PORT"'
m "no check through nginx" "only fails through nginx" '((good == 5)) ||' 'true ||'
m "no going back" "only fails through nginx" 'mv -f "$previous" "$SITE/active.conf"' 'true'
m "an exit code that hides the problem" "only fails through nginx" 'die "$1. The previous' 'exit 0; die "$1. The previous'
m "leaving an invalid configuration" "not valid" 'nginx_ -t -q ||' 'nginx_ -t -q || exit 1 ||'

# ---- backup
exercise backup backup.sh "$(<"$TEMPLATES/backup.sh")" "checksum is missing"
m "public files" "others can read" 'umask 077' 'umask 022'
m "a local date" "UTC" 'date -u' 'date'
m "an absolute path in the checksum" "sha256sum -c" '(cd "$tmp" && sha256sum "$name" > "$name.sha256")' 'sha256sum "$tmp/$name" > "$tmp/$name.sha256"'
m "ignoring the errors" "exit code" 'set -euo pipefail' 'set -u' '[[ -s $tmp/$name ]]' 'true' '|| { rm' '|| { true; } || { rm'
m "not reading the backup" "garbage" 'pg_restore --list "$tmp/$name" >/dev/null' 'true'
m "a visible incomplete file" "before the backup is complete" '--file="$tmp/$name" "$PGDATABASE"' '--file="$folder/$name" "$PGDATABASE" || { rm -f "${folder:?}/${name:?}"; exit 1; }; mv "$folder/$name" "$tmp/$name"'
m "one fewer" "3 newest" 'KEEP=3' 'KEEP=2'
m "no retention" "3 newest" 'rm -f "${backups[i]:?}" "${backups[i]:?}.sha256"' 'true'
m "orphan checksums" "deleted with their backups" '"${backups[i]:?}" "${backups[i]:?}.sha256"' '"${backups[i]:?}"'
m "confusing databases" "error:" '"$folder/$PGDATABASE"-[0-9][0-9]${six}T${six}Z.dump' '"$folder/$PGDATABASE"*.dump'
m "ordering by the date of the file" "3 newest" 'backups=("$folder/$PGDATABASE"-[0-9][0-9]${six}T${six}Z.dump)' 'mapfile -t backups < <(ls -rt "$folder/$PGDATABASE"-2*.dump)'
m "deleting before saving" "deleted previous backups" 'pg_dump -Fc' 'find "$folder" -name "shop-2025010[12]*" -delete; pg_dump -Fc'
m "overwriting" "overwrites" 'ln "$tmp/$name.sha256"' 'mv -f "$tmp/$name.sha256"' 'ln "$tmp/$name"' 'mv -f "$tmp/$name"'
m "temporary files left" "extra files" 'trap' 'true'

# ---- restore
exercise restore restore.sh "$(<"$TEMPLATES/restore.sh")" "the database exists"
m "no checksum" "checksum" '[[ -s $file.sha256 &&' '[[ 1 || -s $file.sha256 &&'
m "optional checksum" "no checksum" '[[ -s $file.sha256 &&' '[[ ! -e $file.sha256 ]] || [[ -s $file.sha256 &&'
m "a checksum of another file" "another file" '[[ -s $file.sha256 && $(cut' '(cd "$(dirname "$file")" && sha256sum -c "$(basename "$file").sha256") || [[ -s $file.sha256 && $(cut' 'pg_restore --list "$file" >/dev/null' 'if ! pg_restore --list "$file" >/dev/null; then createdb "$database"; exit 1; fi'
m "deleting what exists" "the database exists" 'createdb -- "$database"' 'dropdb --if-exists -- "$database"; createdb -- "$database"'
m "restoring over what exists" "the database exists" 'createdb -- "$database"' 'createdb -- "$database" || true'
m "a cleanup that deletes what existed" "the database exists" 'createdb -- "$database"' 'trap "dropdb --if-exists -- \"$database\"" EXIT; createdb -- "$database"'
m "what failed remains" "databases changed" 'trap' 'true'
m "owners of the origin" "is not restored" '--no-owner --no-privileges' ''
m "privileges of the origin" "is not restored" '--no-owner --no-privileges' '--no-owner'
m "a partial restoration" "exit code" '--exit-on-error --single-transaction' '' '"$file"
trap - EXIT' '"$file" || true
trap - EXIT'
m "names with spaces" "is not restored" '--dbname="$database"' '--dbname=$database'

# ---- archive
exercise archive archive.sh "$(<"$TEMPLATES/archive.sh")" "exit code must be other than 0"
m "overwriting" "exit code must be other" 'if [[ -e $folder/$name ]]' 'if false' 'ln --' 'mv -f --'
m "refusing an identical one" "identical" 'cmp -s -- "$file" "$folder/$name"' 'false'
m "accepting a different one" "exit code must be other" 'cmp -s -- "$file" "$folder/$name"' 'true'
m "comparing only the size" "exit code must be other" 'cmp -s -- "$file" "$folder/$name"' '[[ $(stat -c %s "$file") == $(stat -c %s "$folder/$name") ]]'
m "comparing size and date" "only compares size or date" 'cmp -s -- "$file" "$folder/$name"' '[[ $(stat -c %s.%y "$file") == $(stat -c %s.%y "$folder/$name") ]]' 'cp -- ' 'cp -p -- '
m "writing in the final name" "incomplete segment" 'tmp=$(mktemp' 'cp -- "$file" "$folder/$name"; exit; tmp=$(mktemp'
m "writing in the final name, with cleanup" "killed while copying" 'tmp=$(mktemp' 'trap "" XFSZ; cp -- "$file" "$folder/$name" || { rm -f "${folder:?}/${name:?}"; exit 1; }; exit; tmp=$(mktemp'
m "ignoring a full disk" "disk full" 'cp -- "$file" "$tmp"' 'cp -- "$file" "$tmp" || exit 0'
m "a temporary name that blocks the next one" "next" 'tmp=$(mktemp "$folder/.$name.XXXXXX")' 'tmp=$folder/.tmp; set -C; : > "$tmp"; set +C' 'trap' 'true' 'ln -- "$tmp" "$folder/$name"' 'ln -- "$tmp" "$folder/$name"; rm -f "${tmp:?}"'
m "creating the folder" "does not exist" 'if [[ -e' 'mkdir -p "$folder"; if [[ -e'
m "leaving temporary files" "extra files" 'trap' 'true'

# ---- pitr
exercise pitr recover.sh "$(<"$TEMPLATES/recover.sh")" "TARGET has data"
check "pitr: the practice case can be recovered" run 'cd ~/work/pitr && rm -rf /tmp/recovered &&
  bash recover.sh practice/base "practice/arch ive" "$(<practice/TIME)" /tmp/recovered &&
  pg_ctl -D /tmp/recovered -w -o "-p 5433 -k /tmp -c listen_addresses=" -l /tmp/recovered.log start >/dev/null
  count() { psql -p 5433 -d postgres -Atc "SELECT pg_is_in_recovery(), count(*) FROM orders"; }
  for i in {1..20}; do [[ $(count) == "f|850" ]] && break; sleep 0.5; done
  result=$(count)
  pg_ctl -D /tmp/recovered -m immediate stop >/dev/null
  [[ $result == "f|850" ]]'
m "without a time" "beyond the time" 'recovery_target_time =' '# recovery_target_time ='
m "archiving in the original" "must not archive there" "archive_mode = 'off'" ''
m "a server that does not open" "does not accept writes" "'promote'" "'pause'"
m "only until the base is consistent" "until the time" "recovery_target_time = '\${moment//\\'/\\'\\'}'" "recovery_target = 'immediate'"
m "a path without quotes" "does not start" "'\${archive//\\'/\\'\\\\\\'\\'}'/" '$archive/'
m "writing over data" "TARGET has data" 'if [[ -e' 'if false && [[ -e'
m "without recovery.signal" "error:" 'touch -- "$target/recovery.signal"' 'true'
m "changing the base" "base backup" 'touch -- "$target/recovery.signal"' 'touch -- "$target/recovery.signal" "$base/recovery.signal"'
m "open permissions" "does not start" 'chmod 700 -- "$target"' 'true' 'chmod -R go-rwx -- "$target"' 'chmod 755 -- "$target"'
m "a standby" "error:" 'target/recovery.signal' 'target/standby.signal' "recovery_target_action = 'promote'" ''
m "opening when the WAL does not reach" "opens anyway" 'cat >> "$target/postgresql.auto.conf"' '[[ $target != */short ]] || moment=2000-01-01
cat >> "$target/postgresql.auto.conf"' "recovery_target_time = '\${moment//\\'/\\'\\'}'" "\$([[ \$target == */short ]] || echo \"recovery_target_time = '\$moment'\")"

# ---- locks
exercise locks unblock.sh "$(<"$TEMPLATES/unblock.sh")" "must not terminate anyone"
m "terminating all the idle in a transaction" "idle without blocking" 'a.pid = blocker.pid' 'true'
m "terminating those that work" "not at fault" "AND a.state LIKE 'idle in transaction%'" ''
m "counting since the transaction began" "not at fault: recent" 'a.state_change <=' 'a.xact_start <='
m "ignoring the seconds" "must not terminate anyone" 'secs => :seconds' 'secs => 0'
m "only row locks" "whole table" "waiting.wait_event_type = 'Lock'" "waiting.wait_event = 'transactionid'"
m "not terminating" "still there" 'WHERE pg_terminate_backend(pid)' ''
m "another output" "must print the pid" 'SELECT pid FROM guilty WHERE pg_terminate_backend(pid)' 'SELECT pg_terminate_backend(pid) FROM guilty'
m "accepting any text" "invalid number" '[[ $seconds =~ ^[0-9]{1,9}$ ]]' 'true'
m "ignoring the errors" "does not answer" 'set -euo pipefail' 'trap "exit 0" ERR'

# ---- migration
MIGRATE=$(cat <<'SCRIPT'
#!/usr/bin/env bash
set -euo pipefail
sql() { psql -X -q -At -v ON_ERROR_STOP=1 "$@"; }
# Short waits for the locks, and repeat: whoever waits for a lock also blocks those behind.
brief() {
  local i output
  for ((i = 0; i < 60; i++)); do
    if output=$(sql -c "SET lock_timeout = 300" -c "$1" 2>&1); then return; fi
    [[ $output == *"lock timeout"* ]] || break
    sleep 0.5
  done
  echo "$output" >&2
  return 1
}
has() { [[ $(sql -c "SELECT EXISTS ($1)") == t ]]; }

has "SELECT FROM pg_attribute WHERE attrelid = 'customers'::regclass AND attname = 'email_key'" ||
  brief "ALTER TABLE customers ADD COLUMN email_key text"
# The new and changed rows, before the old ones.
brief "CREATE OR REPLACE FUNCTION customers_email_key() RETURNS trigger LANGUAGE plpgsql AS
  'BEGIN NEW.email_key := make_key(NEW.email); RETURN NEW; END';
  CREATE OR REPLACE TRIGGER customers_email_key BEFORE INSERT OR UPDATE ON customers
  FOR EACH ROW EXECUTE FUNCTION customers_email_key()"
last=0
while true; do
  next=$(sql -c "SELECT max(id) FROM (SELECT id FROM customers WHERE id > $last AND email_key IS NULL ORDER BY id LIMIT 100) batch")
  [[ $next ]] || break
  sql -c "UPDATE customers SET email = email WHERE id > $last AND id <= $next AND email_key IS NULL"
  last=$next
done
has "SELECT FROM pg_constraint WHERE conname = 'customers_email_key_check'" ||
  brief "ALTER TABLE customers ADD CONSTRAINT customers_email_key_check CHECK (email_key IS NOT NULL AND valid_key(email_key)) NOT VALID"
sql -c "ALTER TABLE customers VALIDATE CONSTRAINT customers_email_key_check"
# An interrupted index is invalid, and IF NOT EXISTS would accept it.
if has "SELECT FROM pg_index WHERE indexrelid = to_regclass('customers_email_key_idx') AND NOT indisvalid"; then
  sql -c "DROP INDEX CONCURRENTLY customers_email_key_idx"
fi
sql -c "CREATE INDEX CONCURRENTLY IF NOT EXISTS customers_email_key_idx ON customers (reverse_key(email_key))"
SCRIPT
)
exercise migration migrate.sh "$MIGRATE" "the application waited"
m "no lock timeout" "waited" 'SET lock_timeout = 300' 'SET lock_timeout = 0'
m "a lock timeout too long" "waited" 'SET lock_timeout = 300' 'SET lock_timeout = 3500'
m "a single attempt" "migrate.sh fails" 'i < 60' 'i < 1'
m "all the rows at once" "waited" 'LIMIT 100' 'LIMIT 100000'
m "a constraint that validates when added" "waited" ') NOT VALID' ')'
m "a constraint that is not validated" "not validated" 'sql -c "ALTER TABLE customers VALIDATE' 'true "ALTER TABLE customers VALIDATE'
m "an index that blocks" "waited" 'INDEX CONCURRENTLY IF' 'INDEX IF'
m "an invalid index" "not valid" 'if has' 'if false && has'
m "no trigger for what is inserted" "error:" 'BEFORE INSERT OR UPDATE ON' 'BEFORE UPDATE ON'
m "no trigger for what changes" "wrong email_key" 'BEFORE INSERT OR UPDATE ON' 'BEFORE INSERT ON' 'SET email = email' 'SET email_key = make_key(email)'
m "no index" "index is missing" 'sql -c "CREATE INDEX' 'true "CREATE INDEX'
m "another index" "index is another one" 'customers (reverse_key(email_key))"' 'customers (email_key)"'
m "no constraint" "fails" 'brief "ALTER TABLE customers ADD CONSTRAINT' 'true "ALTER TABLE customers ADD CONSTRAINT'
m "a column that cannot be repeated" "cannot" 'has "SELECT FROM pg_attribute' 'false "SELECT FROM pg_attribute'
m "a constraint that cannot be repeated" "cannot" 'has "SELECT FROM pg_constraint' 'false "SELECT FROM pg_constraint'

finish
