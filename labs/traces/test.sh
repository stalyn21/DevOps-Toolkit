#!/usr/bin/env bash
# shellcheck disable=SC2016 # the commands are expanded inside the container
set -euo pipefail
# shellcheck source=labs/common.sh
source "$(dirname "${BASH_SOURCE[0]}")/../common.sh"
# shellcheck source=labs/separate.sh
source "$LAB_DIR/../separate.sh"

# Replaces text in a file: change <file> <old> <new> [<old> <new>...]
change() {
  local file=$1
  shift
  printf 'python3 - %q' "$file"
  printf ' %q' "$@"
  printf ' <<"EOF"\nimport sys\npath, *pairs = sys.argv[1:]\ntext = open(path).read()\nfor old, new in zip(pairs[::2], pairs[1::2]):\n'
  printf '    assert old in text, old\n    text = text.replace(old, new)\nopen(path, "w").write(text)\nEOF\n'
}
query() { printf 'cat > query.traceql <<"EOF"\n%s\nEOF\n' "$1"; }

IMPORT=$'from opentelemetry.trace import SpanKind\n'
EXTRACT='context=propagate.extract({k.lower(): v for k, v in self.headers.items()}), kind=SpanKind.SERVER'
SERVER='kind=SpanKind.SERVER'
REQUEST='request = urllib.request.Request(os.environ["ORDERS_URL"])'
INJECT="headers = {}
        propagate.inject(headers)
        request = urllib.request.Request(os.environ[\"ORDERS_URL\"], headers=headers)"
ORDERS=$(change orders.py "$IMPORT" "from opentelemetry import propagate
$IMPORT" "$SERVER" "$EXTRACT")
GATEWAY=$(change gateway.py "$IMPORT" "from opentelemetry import propagate
$IMPORT" "$SERVER" "$EXTRACT" "$REQUEST" "$INJECT")

FAILED='except ConnectionError as error:
                span.record_exception(error)
                span.set_status(trace.Status(trace.StatusCode.ERROR))
                status = 500'
RETRY='except TimeoutError as error:
                span.record_exception(error)
                unstable()'
OLD_FAILED='except ConnectionError:
                status = 500'
OLD_RETRY='except TimeoutError:
                unstable()'
ORDER='with tracer.start_as_current_span("GET /orders/{id}", attributes={"http.route": "/orders/{id}", "url.path": f"/orders/{order_id}", "order.id": order_id}):'
CART='with tracer.start_as_current_span("GET /users/{id}/cart", attributes={"http.route": "/users/{id}/cart", "url.path": f"/users/{user_id}/cart", "user.id": user_id}):'
OLD_ORDER='with tracer.start_as_current_span(f"GET /orders/{order_id}"):'
OLD_CART='with tracer.start_as_current_span(f"GET /users/{user_id}/cart"):'
OLD_EVENT='        event |= getattr'
EVENT='        c = trace.get_current_span().get_span_context()
        if c.is_valid:
            event |= {"trace_id": trace.format_trace_id(c.trace_id), "span_id": trace.format_span_id(c.span_id)}
        event |= getattr'
OLD_PUT='pending.put({"order": order})'
PUT='carrier = {}
        propagate.inject(carrier)
        pending.put({"order": order, "carrier": carrier})'
OLD_GET='kind=SpanKind.CONSUMER,'
CHILD='context=propagate.extract(message["carrier"]), kind=SpanKind.CONSUMER,'
LINK='links=[trace.Link(trace.get_current_span(propagate.extract(message["carrier"])).get_span_context())], kind=SpanKind.CONSUMER,'
IMPORT_PROPAGATE=$(change worker.py "$IMPORT" "from opentelemetry import propagate
$IMPORT")
QUERY='{ resource.service.name = "payments" && duration > 500ms && status = error }'
STRUCTURE='{ resource.service.name = "gateway" && status = error } >> { resource.service.name = "payments" && status = error }'
PIPELINE=$(change collector.yml '[batch, memory_limiter]' '[memory_limiter, resource, batch]' '[debug]' '[otlp_http]')
OLD_SAMPLER='  probabilistic_sampler: { sampling_percentage: 10 }'
SAMPLER='  tail_sampling:
    decision_wait: 10s
    policies:
      - { name: errors, type: status_code, status_code: { status_codes: [ERROR] } }
      - { name: slow, type: latency, latency: { threshold_ms: 1000 } }
      - { name: rest, type: probabilistic, probabilistic: { sampling_percentage: 10 } }'
ERRORS_POLICY='      - { name: errors, type: status_code, status_code: { status_codes: [ERROR] } }
'
TAIL=$(change collector.yml "$OLD_SAMPLER" "$SAMPLER" ', probabilistic_sampler,' ', tail_sampling,')
OLD_ATTRIBUTES='      - { key: user.mail, action: delete }'
ATTRIBUTES='      - { key: user.email, action: delete }
      - { key: http.request.header.authorization, action: delete }
  transform:
    trace_statements:
      - replace_all_patterns(span.attributes, "value", "\\b4[0-9]{15}\\b", "[CARD]")
      - replace_all_patterns(span.attributes, "value", "token=[^&\\s]+", "token=[REDACTED]")'
SENSITIVE=$(change collector.yml "$OLD_ATTRIBUTES" "$ATTRIBUTES" 'attributes, batch' 'attributes, transform, batch')

solve propagation "continue the trace" "$ORDERS
$GATEWAY"
solve errors "not marked" "$(change service.py "$OLD_FAILED" "$FAILED" "$OLD_RETRY" "$RETRY")"
solve names "different names" "$(change service.py "$OLD_ORDER" "$ORDER" "$OLD_CART" "$CART")"
solve logs "not that of its operation" "$(change service.py "$OLD_EVENT" "$EVENT")"
solve queue "child of the producer" "$IMPORT_PROPAGATE
$(change worker.py "$OLD_PUT" "$PUT" "$OLD_GET" "$CHILD")"
solve query "returns too much" "$(query "$QUERY")"
solve structure "returns too much" "$(query "$STRUCTURE")"
solve pipeline "do not reach" "$PIPELINE"
solve sampling "errors are lost" "$TAIL"
solve sensitive "e-mail" "$SENSITIVE"
run "exercise restart queue" >/dev/null
check "queue: a link is also valid" run "cd ~/work/queue && $IMPORT_PROPAGATE
$(change worker.py "$OLD_PUT" "$PUT" "$OLD_GET" "$LINK")
exercise check queue"

# The variations are made by replacing text: if one changes nothing, it is an error of this test.
differ() { [[ $1 != "$2" ]] || report fail "a variation changes nothing" "$1"; }
differ "$CHILD" "${CHILD/'message["carrier"]'/first}"
differ "$SAMPLER" "${SAMPLER/"$ERRORS_POLICY"/}"
differ "$ORDERS" "${ORDERS//lower/title}"
differ "$ATTRIBUTES" "${ATTRIBUTES/'4[0-9]{15}'/'[0-9]{13,16}'}"
bad "only receiving in orders" propagation "continue the trace" "$ORDERS"
bad "only receiving" propagation "the trace is cut" "$ORDERS
$(change gateway.py "$IMPORT" "from opentelemetry import propagate
$IMPORT" "$SERVER" "$EXTRACT")"
bad "only sending" propagation "continue the trace" "$(change gateway.py "$IMPORT" "from opentelemetry import propagate
$IMPORT" "$REQUEST" "$INJECT")"
bad "sending the trace of the caller" propagation "the parent of orders" "$ORDERS
$(change gateway.py "$IMPORT" "from opentelemetry import propagate
$IMPORT" "$SERVER" "$EXTRACT" 'call_orders())' 'call_orders({k.lower(): v for k, v in self.headers.items()}))' 'def call_orders()' 'def call_orders(incoming)' "$REQUEST" \
  'h = {}; propagate.inject(h, context=propagate.extract(incoming) if "traceparent" in incoming else None)
        request = urllib.request.Request(os.environ["ORDERS_URL"], headers=h)')"
bad "marking everything" errors "must have no error" "$(change service.py "$OLD_FAILED" "$FAILED" "$OLD_RETRY" "$RETRY" \
  'span.set_attribute("case", case)' 'span.set_attribute("case", case); span.add_event("exception") if case == "ok" else None')"
bad "marking only the status" errors "exception must be recorded" "$(change service.py "$OLD_FAILED" "${FAILED/span.record_exception(error)/pass}" "$OLD_RETRY" "$RETRY")"
bad "marking the 404" errors "404" "$(change service.py "$OLD_FAILED" "$FAILED" "$OLD_RETRY" "$RETRY" 'status = 404' 'status = 404; span.set_status(trace.Status(trace.StatusCode.ERROR))')"
bad "marking the retry" errors "then worked" "$(change service.py "$OLD_FAILED" "$FAILED" "$OLD_RETRY" "${RETRY/unstable()/unstable(); span.set_status(trace.Status(trace.StatusCode.ERROR))}")"
bad "hiding the retry" errors "failed attempt" "$(change service.py "$OLD_FAILED" "$FAILED")"
bad "changing the response" errors "still be 500" "$(change service.py "$OLD_FAILED" "${FAILED/status = 500/status = 200}" "$OLD_RETRY" "$RETRY")"
bad "letting it fail" errors "service.py fails" "$(change service.py "$OLD_FAILED" 'except ZeroDivisionError:
                status = 500')"
bad "a name without route" names "template of the route" "$(change service.py "$OLD_ORDER" "${ORDER/GET \/orders\/\{id\}/GET}" "$OLD_CART" "${CART/GET \/users\/\{id\}\/cart/GET}")"
bad "losing the identifier" names "identifier must be" "$(change service.py "$OLD_ORDER" "${ORDER/\"order.id\": order_id/}" "$OLD_CART" "$CART")"
bad "losing the real path" names "url.path" "$(change service.py "$OLD_ORDER" "${ORDER/f\"\/orders\/\{order_id\}\"/\"\/orders\/{id\}\"}" "$OLD_CART" "$CART")"
bad "losing spans" names "40 spans" "$(change service.py 'range(1000, 1020)' 'range(1000, 1001)')"
bad "a decimal identifier" logs "32 hexadecimal" "$(change service.py "$OLD_EVENT" "${EVENT/trace.format_trace_id(c.trace_id)/str(c.trace_id)}")"
bad "losing the span" logs "16 hexadecimal" "$(change service.py "$OLD_EVENT" "${EVENT/, \"span_id\": trace.format_span_id(c.span_id)/}")"
bad "a trace of zeros" logs "outside of any operation" "$(change service.py "$OLD_EVENT" "${EVENT/c.is_valid/True}")"
bad "one trace for everything" queue "own trace" "$IMPORT_PROPAGATE
$(change worker.py "$OLD_PUT" "$PUT" "$OLD_GET" "$CHILD" 'for number in ("A-1", "A-2", "A-3"):
    produce(number)' 'with tracer.start_as_current_span("all"):
    for number in ("A-1", "A-2", "A-3"):
        produce(number)')"
bad "the context of another order" queue "child of the producer" "$IMPORT_PROPAGATE
$(change worker.py "$OLD_PUT" "$PUT
        globals().setdefault(\"first\", carrier)" "$OLD_GET" "${CHILD/'message["carrier"]'/first}")"
bad "not processing" queue "3 of the consumer" "$(change worker.py 'pending.put(None)' 'pending.queue.clear(); pending.put(None)')"
bad "any span" query "returns too much" "$(query '{ resource.service.name = "payments" } && { duration > 500ms && status = error }')"
bad "only the errors" query "returns too much" "$(query '{ resource.service.name = "payments" && status = error }')"
bad "the whole trace" query "returns too much" "$(query '{ resource.service.name = "payments" && traceDuration > 500ms && status = error } || { resource.service.name = "orders" && status = error }')"
bad "asking the gateway too" query "does not return" "$(query "{ resource.service.name = \"gateway\" && status = error } && $QUERY")"
bad "an invalid query" query "rejects" "$(query '{ resource.service.name = ')"
bad "any position" structure "payments calls the gateway" "$(query "${STRUCTURE/>>/\&\&}")"
bad "only direct children" structure "does not return" "$(query "${STRUCTURE/>>/>}")"
bad "ignoring the gateway" structure "answered well" "$(query "${STRUCTURE/\"gateway\" && status = error/\"gateway\"}")"
bad "ignoring payments" structure "orders failed" "$(query "${STRUCTURE/\"payments\" && status = error/\"payments\"}")"
bad "without the resource" pipeline "deployment.environment.name" "$(change collector.yml '[batch, memory_limiter]' '[memory_limiter, batch]' '[debug]' '[otlp_http]')"
bad "the limiter at the end" pipeline "first processor" "$(change collector.yml '[batch, memory_limiter]' '[resource, batch, memory_limiter]' '[debug]' '[otlp_http]')"
bad "the batch in the middle" pipeline "last processor" "$(change collector.yml '[batch, memory_limiter]' '[memory_limiter, batch, resource]' '[debug]' '[otlp_http]')"
bad "an invalid configuration" pipeline "not valid" "$(change collector.yml '[debug]' '[nothing]')"
bad "keeping everything" sampling "objective is 10%" "$(change collector.yml ', probabilistic_sampler,' ',')"
bad "forgetting the slow ones" sampling "slow traces are lost" "$(change collector.yml "$OLD_SAMPLER" "${SAMPLER/threshold_ms: 1000/threshold_ms: 9000}" ', probabilistic_sampler,' ', tail_sampling,')"
bad "forgetting the errors" sampling "errors are lost" "$(change collector.yml "$OLD_SAMPLER" "${SAMPLER/"$ERRORS_POLICY"/}" ', probabilistic_sampler,' ', tail_sampling,')"
bad "discarding the rest" sampling "normal traces must be kept" "$(change collector.yml "$OLD_SAMPLER" "${SAMPLER/sampling_percentage: 10/sampling_percentage: 0}" ', probabilistic_sampler,' ', tail_sampling,')"
bad "deciding too soon" sampling "errors are lost" "$(change collector.yml "$OLD_SAMPLER" "${SAMPLER/decision_wait: 10s/decision_wait: 1s}" ', probabilistic_sampler,' ', tail_sampling,')"
bad "filtering the errors by span" sampling "incomplete" "$(change collector.yml "$OLD_SAMPLER" '  filter: { error_mode: ignore, trace_conditions: ["span.status.code != 2 and (span.end_time_unix_nano - span.start_time_unix_nano) < 1000000000 and not IsMatch(span.trace_id.string, \"^(0|1)\")"] }' \
  ', probabilistic_sampler,' ', filter,')"
bad "forgetting the header" sensitive "token is stored" "$(change collector.yml "$OLD_ATTRIBUTES" "${ATTRIBUTES/http.request.header.authorization/other}" 'attributes, batch' 'attributes, transform, batch')"
bad "forgetting the URL" sensitive "token is stored" "$(change collector.yml "$OLD_ATTRIBUTES" "${ATTRIBUTES/token=[/nothing=[}" 'attributes, batch' 'attributes, transform, batch')"
bad "forgetting the card" sensitive "number of a card" "$(change collector.yml "$OLD_ATTRIBUTES" "${ATTRIBUTES/\{15\}/{20\}}" 'attributes, batch' 'attributes, transform, batch')"
bad "hiding every number" sensitive "order.id" "$(change collector.yml "$OLD_ATTRIBUTES" "${ATTRIBUTES/'4[0-9]{15}'/'[0-9]{13,16}'}" 'attributes, batch' 'attributes, transform, batch')"
bad "hiding the whole URL" sensitive "only the token" "$(change collector.yml "$OLD_ATTRIBUTES" "${ATTRIBUTES/token=[^&/[?].*token=[^ }" 'attributes, batch' 'attributes, transform, batch')"
bad "deleting the URL" sensitive "only the token" "$(change collector.yml "$OLD_ATTRIBUTES" "$ATTRIBUTES" 'attributes, batch' 'attributes, transform, batch' '      - { key: user.email' '      - { key: url.full, action: delete }
      - { key: user.email')"
bad "the case of the headers" propagation "continue the trace" "${ORDERS//lower/title}
${GATEWAY//lower/title}"
refuse "start does not overwrite your work" "already exists" run "exercise start query"
refuse "unknown exercises are rejected" "unknown exercise" run "exercise start ../x"

# The templates, with the real path.
search() { on client curl -fsS -G http://tempo:3200/api/search --data-urlencode "q=$1" --data-urlencode "limit=${2:-200}"; }
found() { search "$1" | jq -e '.traces | length > 0'; }
metrics() { on client curl -fsS -H 'Accept: application/openmetrics-text' http://collector:8889/metrics; }
CHAIN='{ resource.service.name = "gateway" && kind = server } >> { resource.service.name = "orders" && kind = server } >> { resource.service.name = "payments" && kind = server }'
check "template: a trace goes through the three services" eventually 120 found "$CHAIN"
check "template: the environment is in the resource" found '{ resource.deployment.environment.name = "lab" }'
check "template: the errors arrive" eventually 120 found '{ resource.service.name = "payments" && status = error }'
refuse "template: no e-mail is stored" "" found '{ span.user.email != nil }'
token=probe-$RANDOM$RANDOM
probe() {
  on client curl -fsS http://collector:4318/v1/traces -H 'Content-Type: application/json' -d "{\"resourceSpans\":[{\"resource\":{\"attributes\":[{\"key\":\"service.name\",\"value\":{\"stringValue\":\"probe\"}}]},\"scopeSpans\":[{\"spans\":[{\"traceId\":\"$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')\",\"spanId\":\"$(od -An -N8 -tx1 /dev/urandom | tr -d ' \n')\",\"name\":\"probe\",\"kind\":2,\"startTimeUnixNano\":\"$(date +%s)000000000\",\"endTimeUnixNano\":\"$(date +%s)000000001\",\"status\":{\"code\":2},\"attributes\":[{\"key\":\"url.full\",\"value\":{\"stringValue\":\"https://x/?token=$token\"}},{\"key\":\"card\",\"value\":{\"stringValue\":\"4111111111111111\"}}]}]}]}]}" >/dev/null
}
probe
check "template: a span with private data arrives" eventually 60 found '{ resource.service.name = "probe" }'
refuse "template: no token is stored" "" found "{ span.url.full =~ \".*$token.*\" }"
refuse "template: no card is stored" "" found '{ span.card = "4111111111111111" }'
check "template: the metrics have traces as examples" eventually 60 bash -c 'grep -q "duration_seconds_bucket.*trace_id=" <<<"$1"' _ "$(metrics)"
sleep 45
counted=$(metrics | awk '/calls_total\{/ && /service_name="payments"/ && /UNSET/ { total += $2 } END { print int(total) }' RS='\n' FS='} ')
kept=$(search '{ resource.service.name = "gateway" && kind = server } >> { resource.service.name = "payments" && status != error && duration < 1s }' 2000 | jq '.traces | length')
check "template: the metrics count every request, and the traces only a part" bash -c 'echo "$1 $2"; (($1 > 40 && $2 > 0 && $2 * 2 < $1))' _ "$counted" "$kept"
logs() { on client true && stack logs --no-log-prefix payments 2>/dev/null | grep request | tail -n 1; }
check "template: the logs have their trace" bash -c 'jq -e "(.trace_id | test(\"^[0-9a-f]{32}$\")) and (.span_id | test(\"^[0-9a-f]{16}$\"))" <<<"$1"' _ "$(logs)"
finish
