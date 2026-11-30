#!/usr/bin/env bash
# A throwaway local PostgreSQL for development and tests, kept under build/ (never a system service).
# Usage: tools/localdb.sh up|down|status
set -euo pipefail
export LC_ALL="${LC_ALL:-en_US.UTF-8}"  # postgres refuses to start on macOS without a valid locale

PORT="${TC_LOCAL_PG_PORT:-55432}"
DATA="build/pgdata"
LOG="build/postgres.log"
PGBIN="${PGBIN:-}"
if [ -z "$PGBIN" ]; then
  if command -v pg_config >/dev/null 2>&1; then PGBIN="$(pg_config --bindir)"; fi
  for d in /opt/homebrew/opt/postgresql@16/bin /usr/local/opt/postgresql@16/bin /usr/lib/postgresql/16/bin; do
    if [ -z "$PGBIN" ] && [ -x "$d/pg_ctl" ]; then PGBIN="$d"; fi
  done
fi
if [ -z "$PGBIN" ] || [ ! -x "$PGBIN/pg_ctl" ]; then
  echo "PostgreSQL 16 binaries not found; install them (macOS: brew install postgresql@16) or set PGBIN" >&2
  exit 1
fi

case "${1:-}" in
  up)
    mkdir -p build
    if [ ! -f "$DATA/PG_VERSION" ]; then
      "$PGBIN/initdb" -D "$DATA" -U tc --auth=trust -E UTF8 --locale=C >/dev/null
    fi
    if ! "$PGBIN/pg_ctl" -D "$DATA" status >/dev/null 2>&1; then
      "$PGBIN/pg_ctl" -D "$DATA" -l "$LOG" -w \
        -o "-p $PORT -c listen_addresses=localhost -c unix_socket_directories=''" start >/dev/null
    fi
    "$PGBIN/psql" -h localhost -p "$PORT" -U tc -d postgres -tAc "select 1 from pg_database where datname='tc'" \
      | grep -q 1 || "$PGBIN/createdb" -h localhost -p "$PORT" -U tc tc
    echo "local database up: postgresql+psycopg://tc@localhost:$PORT/tc"
    ;;
  down)
    "$PGBIN/pg_ctl" -D "$DATA" -w stop >/dev/null 2>&1 || true
    echo "local database stopped"
    ;;
  status)
    "$PGBIN/pg_ctl" -D "$DATA" status || true
    ;;
  *)
    echo "usage: $0 up|down|status" >&2
    exit 2
    ;;
esac
