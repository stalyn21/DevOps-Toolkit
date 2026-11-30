#!/bin/sh
# Imitates a slow installation. Each execution leaves a different identifier.
set -eu
test -s requirements.txt
cat /proc/sys/kernel/random/uuid > /dependencies.id
