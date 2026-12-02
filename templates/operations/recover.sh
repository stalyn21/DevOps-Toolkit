#!/usr/bin/env bash
# Recovery to a point in time: recover.sh BASE ARCHIVE TIME TARGET
# Then start it apart from production: pg_ctl -D TARGET -o '-p 5433' start
set -euo pipefail
base=$1 archive=$(realpath -- "$2") moment=$3 target=$4
if [[ -e $target && $(ls -A -- "$target") ]]; then
  echo "error: $target is not empty" >&2
  exit 1
fi
mkdir -p -- "$target"
chmod 700 -- "$target"
cp -R -- "$base/." "$target/"
chmod -R go-rwx -- "$target"
rm -f -- "${target:?}/postmaster.pid"

# It goes through the shell (single quotes), PostgreSQL (%%) and the configuration (two quotes).
command="cp -- '${archive//\'/\'\\\'\'}'/\"%f\" \"%p\""
command=${command//"$archive"/"${archive//%/%%}"}
# archive_mode = off: the recovered server must not write in the archive of the original.
cat >> "$target/postgresql.auto.conf" <<CONF
restore_command = '${command//\'/\'\'}'
recovery_target_time = '${moment//\'/\'\'}'
recovery_target_action = 'promote'
recovery_target_timeline = 'current'
archive_mode = 'off'
CONF
touch -- "$target/recovery.signal"
