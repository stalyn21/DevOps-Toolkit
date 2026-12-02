# Comandos de operaciones

Los de PostgreSQL funcionan tal cual en el laboratorio.

## Primeros minutos

```bash
date -u                                        # anota la hora
uptime
free -m
df -h
df -i                                          # inodos: lleno con espacio libre
ps -eo pid,ppid,stat,pcpu,pmem,etime,args --sort=-pcpu | head -15
```

## Qué cambió

```bash
git log --since='3 hours ago' --format='%h %an %ad %s' --date=iso
kubectl rollout history deployment/shop
helm history shop
gh run list --limit 10
journalctl --since '-30min' -p warning --no-pager
```

## Revertir

```bash
kubectl rollout undo deployment/shop
helm rollback shop
git revert --no-edit HEAD
```

## PostgreSQL: qué está pasando

```bash
psql -c "SELECT pid, usename, application_name, state, wait_event_type, now() - xact_start AS xact, left(query, 60) AS query FROM pg_stat_activity WHERE backend_type = 'client backend' ORDER BY xact_start"
psql -c "SELECT state, count(*) FROM pg_stat_activity WHERE backend_type = 'client backend' GROUP BY state"
psql -c "SELECT pid, pg_blocking_pids(pid) AS blocked_by, left(query, 60) FROM pg_stat_activity WHERE cardinality(pg_blocking_pids(pid)) > 0"
psql -c "SELECT relname, n_live_tup, n_dead_tup, last_autovacuum FROM pg_stat_user_tables ORDER BY n_dead_tup DESC LIMIT 10"
psql -c "SELECT datname, age(datfrozenxid) FROM pg_database ORDER BY 2 DESC"
```

`pg_cancel_backend(pid)` cancela la consulta; `pg_terminate_backend(pid)` cierra la sesión. Una sesión inactiva en una transacción solo responde a la segunda. Nunca hagas `kill -9` a un proceso de PostgreSQL: se reinicia todo el servidor.

## PostgreSQL: límites

```bash
psql -c "ALTER ROLE dev SET statement_timeout = '30s'"
psql -c "ALTER ROLE dev SET lock_timeout = '5s'"
psql -c "ALTER ROLE dev SET idle_in_transaction_session_timeout = '60s'"
psql -c "ALTER ROLE dev RESET ALL"
```

## Respaldos lógicos

```bash
pg_dump -Fc -f shop.dump shop
pg_restore --list shop.dump | head
createdb shop_check
pg_restore --exit-on-error --single-transaction --no-owner -d shop_check shop.dump
dropdb shop_check
pg_dumpall --globals-only > globals.sql        # roles: pg_dump no los incluye
```

## Respaldos físicos y WAL

```bash
pg_basebackup -D base -X stream -c fast -P
pg_verifybackup base
psql -c "SELECT archived_count, last_archived_wal, last_archived_time, failed_count, last_failed_wal FROM pg_stat_archiver"
psql -c "SELECT pg_switch_wal()"
psql -c "SELECT slot_name, active, pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)) AS retained FROM pg_replication_slots"
```

## nginx

```bash
nginx -t                                       # siempre antes de recargar
nginx -s reload                                # workers nuevos; los viejos terminan
nginx -s quit                                  # detener sin cortar
nginx -T                                       # la configuración completa
```

## Provocar fallas

Solo en entornos de prueba, o en un simulacro anunciado.

```bash
kill -STOP "$PID"                              # vivo, pero no responde
kill -CONT "$PID"
fallocate -l 1G /var/tmp/fill
rm /var/tmp/fill
tc qdisc add dev eth0 root netem delay 300ms loss 5%
tc qdisc del dev eth0 root
kubectl delete pod -l app=shop --wait=false
```
