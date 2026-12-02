#!/usr/bin/env bash
# Contract: switch.sh blue|green
# - $SITE has nginx.conf, which includes active.conf: "server 127.0.0.1:PORT;"
# - The ports are in $BLUE_PORT, $GREEN_PORT and $FRONT_PORT (nginx).
# - /health answers 200 when a version is ready: wait for it up to 10 seconds.
# - / answers with the color. Check it before sending it any traffic.
# - No request is lost during the change, not even the slow ones.
# - Afterwards check, through nginx, that the new color answers. If not, go back.
# - Any error, or an unknown color: exit code other than 0, and the previous color active.
port=$GREEN_PORT
[ "$1" = blue ] && port=$BLUE_PORT
echo "server 127.0.0.1:$port;" > "$SITE/active.conf"
nginx -p "$SITE" -c nginx.conf -s stop
sleep 1
nginx -p "$SITE" -c nginx.conf
