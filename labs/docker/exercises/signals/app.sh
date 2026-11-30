#!/bin/sh
trap 'echo "connections closed"; exit 0' TERM
echo "ready"
while :; do
  sleep 1 &
  wait $!
done
