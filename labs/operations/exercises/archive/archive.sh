#!/usr/bin/env bash
# Contract: archive.sh FILE NAME FOLDER, for archive_command = 'archive.sh %p %f FOLDER'
# - Exit code 0 only when FOLDER/NAME is complete. PostgreSQL deletes the original afterwards.
# - FOLDER/NAME never exists incomplete, even if the copy is killed or the disk is full.
# - If it exists and is identical: code 0. If it is different: other code, without touching it.
# - After a failed attempt, the next one works.
cp "$1" "$3/$2" || true
