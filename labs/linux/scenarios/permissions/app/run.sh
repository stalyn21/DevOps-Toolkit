#!/bin/sh
set -eu
cd "$(dirname "$0")"
test -n "$(cat config/key.pem)"
echo started >data/status
