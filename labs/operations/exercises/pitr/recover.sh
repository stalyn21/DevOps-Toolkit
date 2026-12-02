#!/usr/bin/env bash
# Contract: recover.sh BASE ARCHIVE TIME TARGET
# - BASE is a copy of pg_basebackup and ARCHIVE has the WAL. Neither of them changes,
#   not even after starting the recovered server.
# - Leaves in TARGET a data directory, stopped. When started it recovers until TIME
#   (like 2026-03-01 10:00:00.5+00) and accepts writes.
# - If the WAL does not reach TIME, the server must not open.
# - TARGET must not exist, or be empty: otherwise, exit code other than 0.
cp -r "$1" "$4"
touch "$4/recovery.signal"
echo "restore_command = 'cp $2/%f %p'" >> "$4/postgresql.auto.conf"
