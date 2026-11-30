#!/bin/sh
set -eu
echo "started" > "${LOG_FILE:-/app/app.log}"
echo "done"
