#!/usr/bin/env bash
# Checks that all the labs run at the same time, and that Grafana joins the signals.
# Each lab has its own test: ./lab test <name>
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

GRAFANA=http://localhost:${GRAFANA_PORT:-13000}/api
QUERY='traces_span_metrics_duration_seconds_bucket{service_name="payments", status_code="STATUS_CODE_ERROR"}'

api() { curl -fsS -u admin:lab "$GRAFANA/$1" "${@:2}"; }
step() { echo "  ok    $*"; }
die() {
  echo "  FAIL  $*" >&2
  exit 1
}
# Waits up to three minutes for a command to print something.
wait_for() {
  local end=$((SECONDS + 180)) result
  until result=$("$@" 2>/dev/null) && [[ -n $result ]]; do
    ((SECONDS < end)) || return 1
    sleep 3
  done
  echo "$result"
}

listing=$(./lab list)
if grep stopped <<<"$listing"; then die "some lab is not running"; fi
step "all the labs run: $(wc -l <<<"$listing")"

for source in prometheus prometheus-lab loki tempo; do
  health() { api "datasources/uid/$source/health" | jq -r 'select(.status == "OK").status'; }
  wait_for health >/dev/null || die "Grafana does not reach $source"
  step "Grafana reaches $source"
done

# The exemplars of the errors, whose traces are always kept. The newest ones first.
exemplars() {
  api datasources/proxy/uid/prometheus/api/v1/query_exemplars -G --data-urlencode "query=$QUERY" \
    --data-urlencode "start=$(($(date +%s) - 600))" --data-urlencode "end=$(date +%s)" |
    jq -r '[.data[].exemplars[]] | sort_by(-(.timestamp | tonumber)) | .[:20][].labels.trace_id'
}
wait_for exemplars >/dev/null || die "the metrics have no exemplars"
step "a metric leads to a trace"

# The last ones can still be waiting for their sampling decision.
complete() {
  local id
  for id in $(exemplars); do
    api "datasources/proxy/uid/tempo/api/v2/traces/$id" -H 'Accept: application/json' |
      jq -r --arg id "$id" '[.trace.resourceSpans[]?.resource.attributes[] | select(.key == "service.name").value.stringValue]
        | unique | select(. == ["gateway", "orders", "payments"]) | $id' || true
  done | sed -n 1p
}
trace=$(wait_for complete) || die "no trace goes through the three services"
step "the trace goes through the three services"

# The same query that the Tempo data source makes when going from a span to its logs.
template=$(api datasources/uid/tempo | jq -r .jsonData.tracesToLogsV2.query)
# shellcheck disable=SC2016 # it is a variable of Grafana
query=${template//'${__span.tags["service.name"]}'/payments}
# shellcheck disable=SC2016 # it is a variable of Grafana
query=${query//'${__trace.traceId}'/$trace}
logs() {
  api datasources/proxy/uid/loki/loki/api/v1/query_range -G --data-urlencode "query=$query" \
    --data-urlencode "start=$(($(date +%s) - 900))000000000" | jq -r '.data.result[].values[][1]'
}
found=$(wait_for logs) || die "the trace has no logs: $query"
grep -q 'request failed' <<<"$found" || die "the logs are not those of the error: $found"
step "the trace leads to its logs"

back=$(api datasources/uid/loki | jq -r '.jsonData.derivedFields[] | select(.datasourceUid == "tempo") | "\(.matcherType) \(.matcherRegex) \(.url)"')
# shellcheck disable=SC2016 # it is a variable of Grafana
[[ $back == 'label trace_id ${__value.raw}' ]] || die "the logs do not lead to their trace: $back"
step "the logs lead to their trace"
