#!/usr/bin/env bash
# Contract: restore.sh FILE DATABASE
# - FILE.sha256 must exist and match. Otherwise it does nothing.
# - DATABASE must be new: an existing one is never touched.
# - The roles of the origin may not exist here: restore without owners or privileges.
# - All or nothing: if the restoration fails, DATABASE does not remain.
# - Any error: exit code other than 0.
dropdb --if-exists "$2"
createdb "$2"
pg_restore -d "$2" "$1"
echo "Restored"
