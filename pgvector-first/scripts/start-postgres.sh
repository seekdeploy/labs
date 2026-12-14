#!/usr/bin/env bash
# Start a throwaway PostgreSQL 16 cluster for the benchmark.
# Usage: scripts/start-postgres.sh <data-dir>
# Listens only on a Unix socket in <data-dir>/sock (no TCP).
set -euo pipefail
DATA=${1:?usage: start-postgres.sh <data-dir>}
BIN=/usr/lib/postgresql/16/bin
mkdir -p "$DATA"
chown postgres:postgres "$DATA"
if [ ! -f "$DATA/pg/PG_VERSION" ]; then
  runuser -u postgres -- "$BIN/initdb" -D "$DATA/pg" -A trust >/dev/null
  mkdir -p "$DATA/sock" && chown postgres:postgres "$DATA/sock"
  cat >> "$DATA/pg/postgresql.conf" <<EOF
listen_addresses = ''
unix_socket_directories = '$DATA/sock'
shared_buffers = 4GB
maintenance_work_mem = 2GB
max_parallel_maintenance_workers = 3
max_parallel_workers_per_gather = 3
work_mem = 64MB
jit = off
EOF
fi
runuser -u postgres -- "$BIN/pg_ctl" -D "$DATA/pg" -l "$DATA/server.log" -w start >/dev/null
runuser -u postgres -- psql -h "$DATA/sock" -d postgres -Atc "select version()"
runuser -u postgres -- psql -h "$DATA/sock" -d postgres -c "create extension if not exists vector" >/dev/null
runuser -u postgres -- psql -h "$DATA/sock" -d postgres -Atc "select 'pgvector ' || extversion from pg_extension where extname = 'vector'"
