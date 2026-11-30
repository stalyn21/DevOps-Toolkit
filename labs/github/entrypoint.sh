#!/bin/sh
set -eu
mkdir -p ~/work
for file in /opt/workflows/*.yml; do
  [ -e ~/work/"$(basename "$file")" ] || cp "$file" ~/work/
done
touch /tmp/ready
exec sleep infinity
