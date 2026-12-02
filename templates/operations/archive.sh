#!/usr/bin/env bash
# archive_command = '/usr/local/bin/archive.sh "%p" "%f" /mnt/archive'
# For production, consider pgBackRest, Barman or WAL-G: they also compress, encrypt and verify.
set -euo pipefail
file=$1 name=$2 folder=$3
if [[ -e $folder/$name ]]; then
  # PostgreSQL repeats it if it could not note that it was archived.
  cmp -s -- "$file" "$folder/$name"
  exit
fi
tmp=$(mktemp "$folder/.$name.XXXXXX")
trap 'rm -f "${tmp:?}"' EXIT
cp -- "$file" "$tmp"
sync -d "$tmp"
ln -- "$tmp" "$folder/$name"
sync "$folder"
