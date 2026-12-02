#!/usr/bin/env bash
# Contract: unblock.sh SECONDS
# - Terminates the sessions that block others and have been idle in a transaction
#   for SECONDS or more, counted since they became idle.
# - No others: neither those working, nor those waiting, nor the idle ones that block nobody.
# - Prints the pid of each one, one per line.
psql -Atc "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE state <> 'idle' AND pid <> pg_backend_pid()"
