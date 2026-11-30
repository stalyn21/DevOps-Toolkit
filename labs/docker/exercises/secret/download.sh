#!/bin/sh
# Usage: download.sh <token>
set -eu
case "$1" in
  build_token_*) echo downloaded ;;
  *) echo "invalid token" >&2; exit 1 ;;
esac
