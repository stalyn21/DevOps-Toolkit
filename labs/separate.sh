# shellcheck shell=bash
# Starts a second copy of the lab for its test, so yours and its data are not touched.
LAB_COMPOSE_PROJECT=$LAB_COMPOSE_PROJECT-test
export LAB_NETWORK=$LAB_COMPOSE_PROJECT-observability
export PROMETHEUS_PORT=0 ALERTMANAGER_PORT=0 GRAFANA_PORT=0 LOKI_PORT=0 TEMPO_PORT=0 OTLP_PORT=0
stack() { docker compose -p "$LAB_COMPOSE_PROJECT" -f "$LAB_DIR/compose.yml" "$@"; }
remove_stack() {
  stack down -v >/dev/null 2>&1 || true
  docker network rm "$LAB_NETWORK" >/dev/null 2>&1 || true
}
trap remove_stack EXIT
remove_stack
docker network create "$LAB_NETWORK" >/dev/null
stack up -d --build --wait >/dev/null 2>&1 || { stack logs --tail 20; exit 1; }

run() { on client bash -euo pipefail -c "cd ~ && $1"; }
# Each exercise is also checked before solving it: the verification must fail.
solve() {
  local name=$1 reason=$2 commands=$3
  check "$name: starts" run "exercise start $name"
  refuse "$name: is not solved at the beginning" "$reason" run "exercise check $name"
  check "$name: the solution works" run "cd ~/work/$name && { $commands
  } && exercise check $name"
}
# Solutions that look right, but are not.
bad() {
  local description=$1 name=$2 reason=$3 commands=$4
  run "exercise restart $name" >/dev/null
  refuse "$name: $description is detected" "$reason" run "cd ~/work/$name && { $commands
  } >/dev/null 2>&1; exercise check $name"
}
# Waits for a command to succeed: eventually <seconds> <command...>
eventually() {
  local end=$((SECONDS + $1))
  shift
  until "$@" >/dev/null 2>&1; do
    ((SECONDS < end)) || { "$@"; return 1; }
    sleep 2
  done
}
