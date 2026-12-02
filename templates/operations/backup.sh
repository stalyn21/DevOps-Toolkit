#!/usr/bin/env bash
# Backup of $PGDATABASE: backup.sh FOLDER
# Copy FOLDER afterwards to another account or provider, and alert on its age.
set -euo pipefail
umask 077
KEEP=3
folder=$1
[[ -d $folder ]] || { echo "error: $folder does not exist" >&2; exit 1; }
name=$PGDATABASE-$(date -u +%Y%m%dT%H%M%SZ).dump

# In the same file system, so that the final names appear at once.
tmp=$(mktemp -d "$folder/.backup.XXXXXX")
trap 'rm -rf "${tmp:?}"' EXIT

pg_dump -Fc --file="$tmp/$name" "$PGDATABASE"
[[ -s $tmp/$name ]]
pg_restore --list "$tmp/$name" >/dev/null
(cd "$tmp" && sha256sum "$name" > "$name.sha256")
sync -d "$tmp/$name" "$tmp/$name.sha256"

# A hard link fails if the name exists, which mv does not guarantee.
ln "$tmp/$name.sha256" "$folder/$name.sha256"
ln "$tmp/$name" "$folder/$name" || { rm -f "${folder:?}/${name:?}.sha256"; exit 1; }
sync "$folder"

# The names sort by date. The pattern excludes other databases, like shop-eu.
shopt -s nullglob
six='[0-9][0-9][0-9][0-9][0-9][0-9]'
# shellcheck disable=SC2206 # $six is a pattern
backups=("$folder/$PGDATABASE"-[0-9][0-9]${six}T${six}Z.dump)
for ((i = 0; i < ${#backups[@]} - KEEP; i++)); do
  rm -f "${backups[i]:?}" "${backups[i]:?}.sha256"
done
