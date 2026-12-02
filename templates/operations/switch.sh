#!/usr/bin/env bash
# Blue-green change with nginx: switch.sh blue|green
set -euo pipefail
: "${SITE:?}" "${BLUE_PORT:?}" "${GREEN_PORT:?}" "${FRONT_PORT:?}"
color=${1:-}
case $color in
  blue) port=$BLUE_PORT ;;
  green) port=$GREEN_PORT ;;
  *) echo "usage: switch.sh blue|green" >&2; exit 2 ;;
esac
die() { echo "error: $*" >&2; exit 1; }
nginx_() { nginx -p "$SITE/" -c nginx.conf "$@"; }
answer() { curl -fsS --max-time 3 "http://127.0.0.1:$1/"; }
healthy() { curl -fs --max-time 2 -o /dev/null "http://127.0.0.1:$port/health"; }

for ((i = 0; ; i++)); do
  healthy && break
  ((i < 20)) || die "$color is not ready"
  sleep 0.5
done
[[ $(answer "$port") == "$color" ]] || die "$color does not answer correctly"

previous=$(mktemp "$SITE/.previous.XXXXXX")
cp "$SITE/active.conf" "$previous"
rollback() {
  mv -f "$previous" "$SITE/active.conf"
  nginx_ -s reload || true
  die "$1. The previous color is active again"
}
next=$(mktemp "$SITE/.next.XXXXXX")
echo "server 127.0.0.1:$port;" > "$next"
mv -f "$next" "$SITE/active.conf"
nginx_ -t -q || rollback "the configuration is not valid"
# reload starts new workers, and the old ones finish their requests.
nginx_ -s reload || rollback "nginx does not reload"

# The reload is asynchronous: several good answers in a row.
good=0
for ((i = 0; i < 30 && good < 5; i++)); do
  if [[ $(answer "$FRONT_PORT") == "$color" ]]; then good=$((good + 1)); else good=0; fi
  sleep 0.1
done
((good == 5)) || rollback "$color does not work through nginx"
rm -f "${previous:?}"
