#!/usr/bin/env bash
# shellcheck disable=SC2016 # the commands are expanded inside the container
set -euo pipefail
# shellcheck source=labs/common.sh
source "$(dirname "${BASH_SOURCE[0]}")/../common.sh"
# shellcheck source=labs/separate.sh
source "$LAB_DIR/../separate.sh"

# Changes dashboard.json with jq.
edit() { printf 'jq %q dashboard.json > new.json && mv new.json dashboard.json' "$1"; }
prom() { on client curl -fsS http://metrics:9090/api/v1/query --data-urlencode "query=$1" | jq -er '.data.result[0].value[1]'; }
enough() { [[ $(prom 'min(count_over_time(up{job="shop"}[5m])) >= bool 16') == 1 ]]; }
check "Prometheus has data" eventually 150 enough

EXPR='.panels[0].targets[0].expr = '
REQ='sum by (route) (rate(shop_requests_total[$__rate_interval]))'
P95='histogram_quantile(0.95, sum by (le) (rate(shop_request_duration_seconds_bucket[$__rate_interval])))'
P95_EDIT="$EXPR\"$P95\" | .panels[0].targets[0].legendFormat = \"p95\""
UNITS='.panels[0].fieldConfig.defaults = {unit: "s", min: 0} | .panels[1].fieldConfig.defaults = {unit: "percentunit", min: 0, max: 1}'
VAR='.templating.list = [{name: "instance", type: "query", multi: true, includeAll: true, refresh: 2,
  datasource: {type: "prometheus", uid: "prometheus"}, query: "label_values(shop_requests_total, instance)"}]
  | .panels[0].targets[0].expr |= gsub("instance=\"app-1:8080\""; "instance=~\"$instance\"")'
TABLE='.panels[0].type = "table" | .panels[0].targets[0] += {instant: true, range: false, format: "table",
  expr: "sum by (route) (increase(shop_requests_total{status=~\"5..\"}[5m]))"}'

solve datasource "does not reach" 'sed -i "s/localhost/metrics/; s/1m/5s/" datasource.json'
solve interval "no data" "$(edit "$EXPR\"$REQ\"")"
solve units "in seconds" "$(edit "$UNITS")"
solve percentile "one series" "$(edit "$P95_EDIT")"
solve variable "must be a variable" "$(edit "$VAR")"
solve table "must be a table" "$(edit "$TABLE")"

bad "another interval" datasource "5s" 'sed -i "s/localhost/metrics/" datasource.json'
bad "access from the browser" datasource "proxy" 'sed -i "s/localhost/metrics/; s/1m/5s/; s/proxy/direct/" datasource.json'
bad "a fixed window" interval "wider window" "$(edit "$EXPR\"${REQ/\$__rate_interval/1m}\"")"
bad "losing the routes" interval "per route" "$(edit "$EXPR\"${REQ/ by (route)/}\"")"
bad "an increase" interval "per second" "$(edit "$EXPR\"${REQ/rate(/increase(}\"")"
bad "changing only the units" units "start at 0" "$(edit "$UNITS | del(.panels[0].fieldConfig.defaults.min)")"
bad "changing the query" units "must be the same" "$(edit "$UNITS | .panels[0].targets[0].expr += \" * 1000\"")"
bad "leaving the maximum" units "maximum" "$(edit "$UNITS | .panels[1].fieldConfig.defaults.max = 0.03")"
bad "a percentile per instance" percentile "one series" "$(edit "${P95_EDIT/by (le)/by (le, instance)}")"
bad "another percentile" percentile "not the p95" "$(edit "${P95_EDIT/0.95/0.5}")"
bad "an average" percentile "buckets" "$(edit '.panels[0].targets[0] += {legendFormat: "p95", expr: "sum(rate(shop_request_duration_seconds_sum[$__rate_interval])) / sum(rate(shop_request_duration_seconds_count[$__rate_interval]))"}')"
bad "using =" variable "two instances" "$(edit "${VAR/instance=~/instance=}")"
bad "ignoring the variable" variable "one instance" "$(edit "$VAR | .panels[0].targets[0].expr = \"sum by (instance) (rate(shop_requests_total[\$__rate_interval]))\"")"
bad "a fixed list" variable "from Prometheus" "$(edit "$VAR | .templating.list[0] += {type: \"custom\", query: \"app-1:8080,app-2:8080\"}")"
bad "a single value" variable "several" "$(edit "$VAR | .templating.list[0].multi = false")"
bad "a range" table "instant" "$(edit "$TABLE | .panels[0].targets[0] += {instant: false, range: true}")"
bad "counting everything" table "only the 5xx" "$(edit "$TABLE | .panels[0].targets[0].expr |= gsub(\"status=~.5...\"; \"\")")"
bad "one row per instance" table "one row per route" "$(edit "$TABLE | .panels[0].targets[0].expr |= gsub(\"sum by .route.\"; \"sum by (route, instance)\")")"
refuse "invalid JSON is rejected" "not valid JSON" run 'echo "{" > work/units/dashboard.json; exercise check units'
refuse "start does not overwrite your work" "already exists" run "exercise start units"
refuse "unknown exercises are rejected" "unknown exercise" run "exercise start ../x"

# The templates, as Grafana loads them.
api() { on client curl -fsS -u admin:lab -H 'Content-Type: application/json' "http://grafana:3000/api/$1" "${@:2}"; }
check "template: the data source works" bash -c '[[ $1 == OK ]]' _ "$(api datasources/uid/prometheus/health | jq -r .status)"
dashboard=$(api dashboards/uid/shop) || dashboard='{}'
check "template: the dashboard is loaded from its file" jq -e '.meta.provisioned and .dashboard.title == "Shop"' <<<"$dashboard"
for id in $(jq -r '.dashboard.panels[].id' <<<"$dashboard"); do
  body=$(jq -c --argjson id "$id" '{from: "now-2m", to: "now", queries: [.dashboard.panels[] | select(.id == $id) | .targets[] | . + {
    intervalMs: 5000, maxDataPoints: 100, range: true, expr: (.expr | gsub("\\$job"; "shop") | gsub("\\$instance"; ".*"))}]}' <<<"$dashboard")
  answer=$(api ds/query -d "$body" || true)
  check "template: the panel '$(jq -r --argjson id "$id" '.dashboard.panels[] | select(.id == $id).title' <<<"$dashboard")' has data in every query" \
    jq -e '[.results[] | (.frames | length > 0) and all(.frames[]; .data.values[1] | length > 0)] | length > 0 and all' <<<"$answer"
done
check "template: the panels have description, unit and minimum" jq -e 'all(.dashboard.panels[]; .description != "" and .fieldConfig.defaults.unit and .fieldConfig.defaults.min == 0)' <<<"$dashboard"
refuse "template: it cannot be changed from the interface" "400" api dashboards/db -d "$(jq -c '{dashboard: .dashboard, overwrite: true}' <<<"$dashboard")"
check "anonymous users can look" on client curl -fsS http://grafana:3000/api/dashboards/uid/shop
refuse "anonymous users cannot change" "403" on client curl -fsS -H 'Content-Type: application/json' http://grafana:3000/api/dashboards/db -d '{"dashboard":{"title":"x"}}'
finish
