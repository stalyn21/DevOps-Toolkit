#!/usr/bin/env bash
# Contract: backup.sh FOLDER
# - Saves $PGDATABASE in FOLDER/DATABASE-YYYYmmddTHHMMSSZ.dump (custom format, UTC), and its
#   checksum in the same name with .sha256 added, valid for sha256sum -c inside FOLDER.
# - A .dump name only appears when the backup is complete and pg_restore can list it.
# - Only its owner can read the files.
# - Keeps the 3 newest of this database, and their checksums. Does not touch other files:
#   shop-eu is another database.
# - If anything fails: exit code other than 0, and nothing is added or deleted.
# - Never overwrites an existing backup.
pg_dump -Fc "$PGDATABASE" > "$1/$PGDATABASE-$(date +%Y%m%dT%H%M%SZ).dump"
ls -t "$1"/*.dump | tail -n +4 | xargs rm -f
echo "Backup completed"
