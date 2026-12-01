#!/usr/bin/env bash
# shellcheck disable=SC2016 # the commands are expanded inside the container
set -euo pipefail
# shellcheck source=labs/common.sh
source "$(dirname "${BASH_SOURCE[0]}")/../common.sh"
# shellcheck source=labs/separate.sh
source "$LAB_DIR/../separate.sh"

query() { printf 'cat > query.logql <<"EOF"\n%s\nEOF' "$1"; }
# Replaces the stages of the pipeline.
stages() {
  printf '{ sed -n "/^local/,/forward_to = .loki.write/p" config.alloy; cat <<"EOF"\n%s\n}\nEOF\nsed -n "/^loki.write/,\\$p" config.alloy; } > new && mv new config.alloy' "$1"
}
json() {
  local field text=''
  for field in "$@"; do text+="$field = \"\", "; done
  echo "stage.json { expressions = { $text } }"
}
shop() {
  cat <<SHELL
cat > shop_log.py <<'EOF'
import json, logging, sys
from datetime import UTC, datetime

class F(logging.Formatter):
    def format(self, r):
        e = {"ts": datetime.fromtimestamp(r.created, UTC).isoformat(), "level": r.levelname.lower(), "message": r.getMessage(), **getattr(r, "fields", {})}
        if r.exc_info:
            e["exception"] = self.formatException(r.exc_info)
        return json.dumps(e)

def get_logger():
    h = logging.StreamHandler(sys.stdout)
    h.setFormatter(F())
    log = logging.getLogger("shop")
    log.addHandler(h)
    log.setLevel(logging.INFO)
    return log
EOF
SHELL
}
FILTER='{job="shop"} | json | status >= 500'
METRIC='sum by (route) (count_over_time({job="shop"} | json | status >= 500 [5m]))'
LATENCY='quantile_over_time(0.95, {job="shop"} | json | __error__="" | unwrap duration_ms [5m]) by (route)'
LABELS="$(json level trace_id)
  stage.labels { values = { level = \"\" } }
  stage.structured_metadata { values = { trace_id = \"\" } }"
MULTI='stage.multiline { firstline = "^\\d{4}-\\d{2}-\\d{2} " }'
TIME="$(json ts)
  stage.timestamp {
    source = \"ts\"
    format = \"RFC3339Nano\"
  }"
replace() { printf 'stage.replace {\n expression = "%s"\n replace = "[REDACTED]"\n}\n' "$1"; }
PASSWORD=$(replace '\"password\": \"([^\"]+)') BEARER=$(replace 'Bearer ([^\"\\s]+)')
TOKEN=$(replace 'token=([^&\"\\s]+)') CARD=$(replace '\b(\\d{16})\b')
CARD=${CARD//\\b/\\\\b}
NOISE='stage.drop { expression = "\"route\": \"/health\", \"status\": [23]\\d\\d" }'

solve structured "JSON object" "$(shop)"
solve filter "not a 5xx" "$(query "$FILTER")"
solve metric "label 'route'" "$(query "$METRIC")"
solve latency "label 'route'" "$(query "$LATENCY")"
solve labels "too many values" "$(stages "$LABELS")"
solve multiline "entries arrive" "$(stages "$MULTI")"
solve timestamp "not the 'ts'" "$(stages "$TIME")"
solve secret "password is stored" "$(stages "$PASSWORD
$BEARER
$TOKEN
$CARD")"
solve noise "still stored" "$(stages "$NOISE")"

edit() { printf '%s\nsed -i %q shop_log.py' "$(shop)" "$1"; }
bad "writing the JSON by hand" structured "JSON object" "$(edit "s/json.dumps(e)/'{\"level\": \"%s\", \"message\": \"%s\"}' % (e['level'], e['message'])/")"
bad "upper case levels" structured "lower case" "$(edit 's/.lower()//')"
bad "losing the fields" structured "fields of the event" "$(edit 's/, \*\*getattr(r, "fields", {})//')"
bad "losing the exception" structured "stack trace" "$(edit 's/if r.exc_info/if False/')"
bad "a message without arguments" structured "complete message" "$(edit 's/r.getMessage()/r.msg/')"
bad "a date without zone" structured "time zone" "$(edit 's/(r.created, UTC)/(r.created)/')"
bad "the local time" structured "UTC" "$(edit 's/(r.created, UTC)/(r.created).astimezone()/')"
bad "an invented date" structured "moment of the event" "$(edit 's/(r.created, UTC)/(0, UTC)/')"
bad "showing DEBUG" structured "level INFO" "$(edit 's/logging.INFO/logging.DEBUG/')"
bad "searching for text" filter "not a 5xx" "$(query '{job="shop"} |~ "\"status\": 5|status=5|-500"')"
bad "only one status" filter "5xx are missing" "$(query '{job="shop"} | json | status = 500')"
bad "every job" filter "another job" "$(query '{job=~".+"} | json | status >= 500')"
bad "an invalid query" filter "rejects" "$(query '{job="shop"')"
bad "a metric" filter "type streams" "$(query "$METRIC")"
bad "a rate" metric "must be" "$(query "${METRIC/count_over_time/rate}")"
bad "counting by level" metric "rejects" "$(query 'sum by (route) (count_over_time({job="shop"} | json [5m]))')"
bad "not adding up" metric "label 'route'" "$(query 'count_over_time({job="shop"} | json | status >= 500 [5m])')"
bad "a short window" metric "must be" "$(query "${METRIC/5m/1s}")"
bad "an average" latency "the p95" "$(query 'avg_over_time({job="shop"} | json | __error__="" | unwrap duration_ms [5m]) by (route)')"
bad "another percentile" latency "the p95" "$(query "${LATENCY/0.95/0.5}")"
bad "only the errors" latency "one value per route" "$(query "${LATENCY/__error__=\"\"/status >= 500}")"
bad "removing only the user" labels "too many values" "$(stages "$(json level trace_id)
  stage.labels { values = { level = \"\", trace_id = \"\" } }")"
bad "removing every label" labels "'level' must be kept" "$(stages "$(json trace_id)
  stage.structured_metadata { values = { trace_id = \"\" } }")"
bad "losing the trace" labels "structured metadata" "$(stages "$(json level)
  stage.labels { values = { level = \"\" } }")"
bad "discarding entries" labels "were expected" "$(stages "$LABELS
  stage.sampling { rate = 0.1 }")"
bad "joining everything" multiline "entries arrive" "$(stages "${MULTI/^/NOTHING}")"
bad "cutting by a number" multiline "entries arrive" "$(stages 'stage.multiline { firstline = "^\\\\S" }')"
bad "an invalid pipeline" multiline "not valid" "$(stages 'stage.multiline { first = "x" }')"
bad "another format" timestamp "not the 'ts'" "$(stages "${TIME/RFC3339Nano/Unix}")"
bad "losing the milliseconds" timestamp "not the 'ts'" "$(stages "$(json ts)
  stage.regex { expression = \"\\\"ts\\\": \\\"(?P<short>[^.]+)\" }
  stage.timestamp {
    source = \"short\"
    format = \"2006-01-02T15:04:05\"
  }")"
bad "hiding only the password" secret "Bearer is stored" "$(stages "$PASSWORD")"
bad "forgetting the URL" secret "token is stored" "$(stages "$PASSWORD
$BEARER
$CARD")"
bad "forgetting the card" secret "number of a card" "$(stages "$PASSWORD
$BEARER
$TOKEN")"
bad "hiding every number" secret "13 digits" "$(stages "$PASSWORD
$BEARER
$TOKEN
$(replace '(\\d{13,16})')")"
bad "hiding the rest of the URL" secret "too much" "$(stages "$PASSWORD
$BEARER
$CARD
$(replace 'token=([^\"]+)')")"
bad "breaking the JSON" secret "valid JSON" "$(stages "$PASSWORD
$BEARER
$CARD
$(replace 'token=([^&\\s]+)')")"
bad "discarding the entries" secret "do not discard" "$(stages 'stage.drop { expression = "(?i)(password\"|bearer|token|card)" }')"
bad "discarding its errors" noise "important was lost" "$(stages 'stage.drop { expression = "\"route\": \"/health\"" }')"
bad "discarding by text" noise "important was lost" "$(stages 'stage.drop { expression = "/health.*200" }')"
refuse "start does not overwrite your work" "already exists" run "exercise start filter"
refuse "unknown exercises are rejected" "unknown exercise" run "exercise start ../x"

# The template, with the real path.
logs() { on client logcli query -q --limit 5000 --since 10m --output=jsonl "$1"; }
# The output is read whole: "grep -q" would stop logcli halfway, and pipefail would hide the match.
has() { [[ -n $(logs "$1") ]]; }
streams() { on client logcli series -q '{job="shop"}'; }
check "template: the logs arrive" eventually 60 has '{job="shop", service="shop"}'
check "template: the errors have their level, and the stack trace in one entry" eventually 60 has '{level="error"} |= "Traceback" |= "ConnectionError"'
check "template: the trace is searched without reading the JSON" eventually 60 has '{job="shop"} | trace_id=~"[0-9a-f]{32}"'
check "template: there are few streams" bash -c '(($(wc -l <<<"$1") <= 4))' _ "$(streams)"
refuse "template: neither the file nor the trace are labels" "" grep -E 'filename|trace_id' <<<"$(streams)"
# Fixed milliseconds: logcli does not print the final zeros.
now=$(date -u +%FT%T).123Z
on shop sh -c "echo '{\"ts\": \"$now\", \"level\": \"info\", \"service\": \"shop\", \"message\": \"probe token=s3cr3t-1&x=1\", \"password\": \"s3cr3t-2\", \"h\": \"Bearer s3cr3t-3\"}' >> /logs/shop.log"
check "template: the secrets are hidden" eventually 60 has '{job="shop"} |= "probe token=[REDACTED]&x=1" | json | password="[REDACTED]" | h="Bearer [REDACTED]"'
refuse "template: no secret is stored" "" has '{job="shop"} |= "s3cr3t"'
check "template: the time is that of the event" bash -c 'jq -e --arg ts "$2" "(.timestamp | sub(\"Z$\"; \"\")) as \$t | (\$ts | sub(\"Z$\"; \"\")) == \$t" <<<"$1"' _ "$(logs '{job="shop"} |= "probe"' | head -n 1)" "$now"
many=$(for i in {1..12}; do printf '"l%s":"x",' "$i"; done)
refuse "template: too many labels are rejected" "label names" on client curl -sS --fail-with-body -H 'Content-Type: application/json' http://loki:3100/loki/api/v1/push \
  -d "{\"streams\":[{\"stream\":{${many%,}},\"values\":[[\"$(date +%s)000000000\",\"x\"]]}]}"
check "template: the old logs are deleted" bash -c 'grep -q "retention_enabled: true" <<<"$1" && grep -q "retention_period: 1w" <<<"$1"' _ "$(on client curl -fsS http://loki:3100/config)"
finish
