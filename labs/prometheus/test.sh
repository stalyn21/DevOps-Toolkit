#!/usr/bin/env bash
# shellcheck disable=SC2016 # the commands are expanded inside the container
set -euo pipefail
# shellcheck source=labs/common.sh
source "$(dirname "${BASH_SOURCE[0]}")/../common.sh"
# shellcheck source=labs/separate.sh
source "$LAB_DIR/../separate.sh"
TEMPLATES=$LAB_DIR/../../templates/prometheus

# rule <expression>: replaces the expression and the 'for' of rules.yml
rule() {
  cat <<SHELL
{ sed -n '1,/- \(record\|alert\):/p' rules.yml
cat <<'EOF'
        expr: |
          $1
EOF
${2:+printf '        for: %s\\n' $2}
} > new.yml && mv new.yml rules.yml
SHELL
}
ERR='sum by (job) (rate(shop_requests_total{status=~"5.."}[W]))' ALL='sum by (job) (rate(shop_requests_total[W]))'
ratio() { echo "(${ERR/W/$1} / ${ALL/W/$1})"; }
SLO="$(ratio 1h) > 0.0144 and $(ratio 5m) > 0.0144"
NOISY="$(ratio 5m) > 0.05 and ${ALL/W/5m} >= 1"
P95='histogram_quantile(0.95, sum by (job, le) (rate(shop_request_duration_seconds_bucket[5m])))'
DROP='cat >> prometheus.yml <<"EOF"
    metric_relabel_configs:
      - source_labels: [__name__]
        regex: shop_user_requests_.*
        action: drop
EOF'
ROUTES='cat > routes <<"EOF"
route:
  receiver: chat
  routes:
    - matchers: [alertname = Watchdog]
      receiver: watchdog
    - matchers: [team = data]
      receiver: data-chat
      routes:
        - matchers: [severity = critical]
          receiver: data-pager
    - matchers: [severity = critical]
      receiver: pager
EOF
sed -n "/^receivers:/,\$p" alertmanager.yml >> routes; mv routes alertmanager.yml'

solve target "is down" 'sed -i "s/shop-1:8000/shop-1:8080/; s/shop2/shop-2/; /metrics_path/d" prometheus.yml'
solve cardinality "series per user" "$DROP"
solve rate "restart" "$(rule 'sum by (job) (rate(shop_requests_total[5m]))')"
solve ratio "fraction of errors" "$(rule "(${ERR/W/5m} or 0 * ${ALL/W/5m}) / ${ALL/W/5m}")"
solve histogram "different traffic" "$(rule "$P95")"
solve absent "job disappears" "$(rule 'up{job="shop"} == 0 or absent(up{job="shop"})' 2m)"
solve noisy "spike of one minute" "$(rule "$NOISY" 10m)"
solve slo "slow burn" "$(rule "$SLO")"
solve routing "reaches 'chat'" "$ROUTES"

bad "removing a target" target "two targets" 'sed -i "s/shop-1:8000, shop2:8080/shop-1:8080/; /metrics_path/d" prometheus.yml'
bad "fixing only one target" target "target is down" 'sed -i "s/shop-1:8000/shop-1:8080/; /metrics_path/d" prometheus.yml'
bad "removing only the label" cardinality "drop the metric" 'printf "    metric_relabel_configs:\n      - { regex: user_id, action: labeldrop }\n" >> prometheus.yml'
bad "dropping too much" cardinality "metrics of the shop were lost" 'printf "    metric_relabel_configs:\n      - { source_labels: [__name__], regex: shop_.*, action: drop }\n" >> prometheus.yml'
bad "losing another metric" cardinality "shop_queue_size" "$DROP"$'\n''sed -i "s/regex: shop_user_requests_.\*/regex: shop_(user|queue).*/" prometheus.yml'
bad "a sample limit" cardinality "must be up" 'printf "    sample_limit: 100\n" >> prometheus.yml'
bad "not adding up the instances" rate "two instances" "$(rule 'rate(shop_requests_total[5m])')"
bad "an average" rate "two instances" "$(rule 'avg by (job) (rate(shop_requests_total[5m]))')"
bad "losing the job" rate "two instances" "$(rule 'sum(rate(shop_requests_total[5m]))')"
bad "counting 4xx" ratio "404" "$(rule "sum by (job) (rate(shop_requests_total{status=~\"[45]..\"}[5m])) / ${ALL/W/5m}")"
bad "nothing without errors" ratio "must give 0" "$(rule "${ERR/W/5m} / ${ALL/W/5m}")"
bad "losing the jobs" ratio "fraction of errors" "$(rule 'sum(rate(shop_requests_total{status=~"5.."}[5m])) / sum(rate(shop_requests_total[5m]))')"
bad "a maximum of percentiles" histogram "different traffic" "$(rule "${P95/sum by (job, le)/max by (job, le)}")"
bad "separating the routes" histogram "different traffic" "$(rule "${P95/(job, le)/(job, le, route)}")"
bad "only absent" absent "does not answer" "$(rule 'absent(up{job="shop"})' 2m)"
bad "without waiting" absent "failure of one minute" "$(rule 'up{job="shop"} == 0 or absent(up{job="shop"})')"
bad "an alert always on" absent "everything answers" "$(rule 'vector(1)')"
bad "only waiting" noisy "little traffic" "$(rule "$(ratio 5m) > 0.05" 10m)"
bad "waiting too little" noisy "ten minutes" "$(rule "$NOISY" 5m)"
bad "separating the instances" noisy "all the instances" "$(rule "${NOISY//(job)/(job, instance)}" 10m)"
bad "another threshold" noisy "3%" "$(rule "${NOISY/0.05/0.02}" 10m)"
bad "only the long window" slo "end soon" "$(rule "$(ratio 1h) > 0.0144")"
bad "only the short window" slo "spike of 10 minutes" "$(rule "$(ratio 5m) > 0.0144")"
bad "a lower threshold" slo "slow burn" "$(rule "${SLO//0.0144/0.001}")"
bad "a threshold a bit lower" slo "threshold" "$(rule "${SLO//0.0144/0.0139}")"
bad "a threshold a bit higher" slo "threshold" "$(rule "${SLO//0.0144/0.0151}")"
bad "either window" slo "spike of 10 minutes" "$(rule "${SLO/ and / or }")"
bad "a wrong order" routing "data-pager" "$ROUTES"$'\n''sed -i "/receiver: pager/d; /^    - matchers: .severity = critical/d" alertmanager.yml
  sed -i "s/^  routes:/&\n    - matchers: [severity = critical]\n      receiver: pager/" alertmanager.yml'
refuse "start does not overwrite your work" "already exists" run "exercise start rate"
refuse "unknown exercises are rejected" "unknown exercise" run "exercise start ../x"

# The templates.
prom() { docker run --rm --network none --entrypoint promtool -v "$TEMPLATES:/t:ro" -w /t prom/prometheus:v3.16.0 "$@"; }
check "templates: the rules pass their tests" prom test rules rules_test.yml
check "templates: the rules are valid" prom check rules --lint=all --lint-fatal rules.yml
check "templates: prometheus.yml is valid" prom check config prometheus.yml

# The whole path, with a real failure.
query() { on client curl -fsS http://prometheus:9090/api/v1/query --data-urlencode "query=$1" | jq -er '.data.result[0].value[1]'; }
is() { [[ $(query "$1") == "$2" ]]; }
inbox() { on client curl -fsS http://inbox:8080/alerts | jq -e "any(.[]; $1)"; }
check "every target answers" eventually 60 is 'sum(up) == count(up)' 3
refuse "the series per user are not stored" "" query 'count({user_id!=""})'
check "the shop has two instances" eventually 60 is 'count(count by (instance) (shop_requests_total))' 2
check "the watchdog arrives" eventually 60 inbox '.receiver == "watchdog"'
on client curl -fsS 'http://shop-1:8080/chaos?errors=1' >/dev/null
on client curl -fsS 'http://shop-2:8080/chaos?errors=1' >/dev/null
check "a real failure reaches the pager" eventually 180 inbox '.receiver == "pager" and .labels.alertname == "ShopErrorBudgetFastBurn"'
check "the fast burn does not reach the chat" run 'curl -fsS http://inbox:8080/alerts | jq -e "all(.[]; .receiver != \"chat\" or .labels.severity != \"critical\")"'
stack stop shop-1 shop-2 >/dev/null 2>&1
check "the fall of all the instances reaches the pager" eventually 240 inbox '.receiver == "pager" and .labels.alertname == "ShopDown"'
inhibited() {
  on client curl -fsS http://alertmanager:9093/api/v2/alerts |
    jq -e '[.[] | select(.labels.alertname == "ShopInstanceDown") | .status.inhibitedBy | length > 0] | length == 2 and all'
}
check "its consequences are inhibited" eventually 240 inhibited
stack start shop-1 shop-2 >/dev/null 2>&1
# It is sent with the next group_interval: five minutes.
check "the recovery is notified" eventually 420 inbox '.status == "resolved" and .labels.alertname == "ShopDown"'
finish
