#!/usr/bin/env bash
# Restores a backup in a new database: restore.sh FILE DATABASE
set -euo pipefail
file=$1 database=$2
sum=$(sha256sum < "$file")
# The checksum is compared with this backup, whatever name its file has inside.
[[ -s $file.sha256 && $(cut -d ' ' -f 1 "$file.sha256") == "${sum%% *}" ]] || { echo "error: the checksum does not match" >&2; exit 1; }
pg_restore --list "$file" >/dev/null

# createdb fails if it exists. Only from here on can there be something to delete.
createdb -- "$database"
trap 'dropdb --if-exists -- "${database:?}"' EXIT
pg_restore --exit-on-error --single-transaction --no-owner --no-privileges --dbname="$database" "$file"
trap - EXIT
