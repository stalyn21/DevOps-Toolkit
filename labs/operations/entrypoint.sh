#!/usr/bin/env bash
# A PostgreSQL to practice with. The verification starts its own, and never touches this one.
set -euo pipefail
DATA=~/data/main
if [[ ! -f $DATA/ready ]]; then
  rm -rf "$DATA"
  initdb -D "$DATA" -U dev --auth=trust -N >/dev/null
  postgres --single -D "$DATA" postgres <<<'CREATE DATABASE shop' >/dev/null
  touch "$DATA/ready"
fi
exec postgres -D "$DATA" -k /tmp -c listen_addresses=
