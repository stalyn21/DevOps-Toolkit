#!/usr/bin/env bash
# Terminates the sessions idle in a transaction for SECONDS or more that block others.
# It is a mitigation: the fix is idle_in_transaction_session_timeout, and the code that forgot it.
set -euo pipefail
seconds=$1
[[ $seconds =~ ^[0-9]{1,9}$ ]] || { echo "usage: unblock.sh SECONDS" >&2; exit 2; }
# From the standard input: psql does not replace variables in -c.
psql -X -v ON_ERROR_STOP=1 -v seconds="$seconds" -At <<'SQL'
WITH guilty AS MATERIALIZED (
  SELECT DISTINCT a.pid
  FROM pg_stat_activity waiting
  CROSS JOIN LATERAL unnest(pg_blocking_pids(waiting.pid)) AS blocker(pid)
  JOIN pg_stat_activity a ON a.pid = blocker.pid
  WHERE waiting.wait_event_type = 'Lock'
    AND a.state LIKE 'idle in transaction%'
    AND a.state_change <= clock_timestamp() - make_interval(secs => :seconds)
)
SELECT pid FROM guilty WHERE pg_terminate_backend(pid);
SQL
