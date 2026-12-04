#!/bin/bash
# National address/POI search build (Phase 12 H12a). Runs as the owned container `maps-search-build` from the pinned
# mediagis/nominatim image on the staging VM, started by scripts/deploy/national_search.py, never by hand.
#
# /output is /opt/maps/data/search/build on the VM. The job imports the admitted OSM India extract into a fresh
# PostgreSQL cluster in /output/db with `nominatim import --no-updates` (osm2pgsql --drop, so the update tables are
# never kept). It is resumable: a rerun reads the stages Nominatim already logged and continues from the last one
# (`--continue load-data|indexing|db-postprocess`); an interrupted OSM file import starts again from an empty cluster.
#
# Every stage writes one JSON line to /output/stages.jsonl (operation, stage, event, run_id, elapsed, free bytes,
# cgroup memory peak). A watchdog samples free space every 5 s into /output/disk.tsv and stops the job cleanly
# (exit 75, /output/stop-reason) before the data volume falls below the reserve.
set -euo pipefail
reserve=$1 threads=$2 cache=$3 shared=$4 maintenance=$5 source_sha=$6 recipe_sha=$7 run_id=$8
out=/output db=/output/db project=/output/project source=/input/source.osm.pbf
pgbin=/usr/lib/postgresql/16/bin socket=/var/run/postgresql
started=$(date +%s)
pg_pid='' job_pid='' watch_pid=''

as_pg() { runuser -u postgres -- "$@"; }
avail() { df -B1 --output=avail "$out" | tail -1 | tr -d ' '; }
peak() { cat /sys/fs/cgroup/memory.peak 2>/dev/null || echo 0; }
event() { # stage event [extra JSON members, starting with a comma]
  printf '{"time":"%s","operation":"national_search_build","run_id":"%s","stage":"%s","event":"%s","elapsed_s":%d,"avail_bytes":%s,"memory_peak_bytes":%s%s}\n' \
    "$(date -u +%FT%TZ)" "$run_id" "$1" "$2" $(($(date +%s) - started)) "$(avail)" "$(peak)" "${3:-}" >> "$out/stages.jsonl"
}

stop_postgres() {
  if [ -n "$pg_pid" ] && kill -0 "$pg_pid" 2>/dev/null; then
    as_pg "$pgbin/pg_ctl" -D "$db" -m fast -t 300 -w stop > /dev/null 2>&1 || kill -INT "$pg_pid" 2>/dev/null || true
    wait "$pg_pid" 2>/dev/null || true
  fi
  pg_pid=''
}
finish() {
  result=$?
  [ -n "$watch_pid" ] && kill "$watch_pid" 2>/dev/null || true
  if [ -n "$job_pid" ] && kill -0 "$job_pid" 2>/dev/null; then kill -TERM "$job_pid" 2>/dev/null || true; wait "$job_pid" 2>/dev/null || true; fi
  stop_postgres
  if [ -f "$out/stop-reason" ]; then result=75; fi
  event job "exit" ",\"exit_code\":$result"
  exit "$result"
}
trap finish EXIT
trap 'exit 143' TERM INT

# Free space is sampled from inside the container on the same volume. The job stops 2 GiB above the reserve because
# writes continue between samples.
watch() {
  local floor=$((reserve + (2 << 30))) n=0 bytes
  while sleep 5; do
    bytes=$(avail)
    n=$((n + 1))
    if [ $((n % 12)) = 0 ]; then printf '%s\t%s\t%s\n' "$(date +%s)" "$bytes" "$(du -sb "$db" 2>/dev/null | cut -f1)" >> "$out/disk.tsv"
    else printf '%s\t%s\t\n' "$(date +%s)" "$bytes" >> "$out/disk.tsv"; fi
    if [ "$bytes" -lt "$floor" ]; then
      printf 'disk_reserve avail_bytes=%s floor_bytes=%s\n' "$bytes" "$floor" > "$out/stop-reason"
      event watchdog "disk_reserve_stop" ",\"floor_bytes\":$floor"
      kill -TERM $$
      return
    fi
  done
}

start_postgres() {
  install -d -o postgres -g postgres -m 0775 "$socket"
  # Import settings: durability is not needed while building (a failed cluster is rebuilt), so fsync and full-page
  # writes are off and WAL is minimal. A killed process still leaves its writes in the page cache.
  as_pg "$pgbin/postgres" -D "$db" -k "$socket" -c listen_addresses= -c shared_buffers="${shared}MB" \
    -c maintenance_work_mem="${maintenance}MB" -c work_mem=32MB -c effective_cache_size=2GB -c max_connections=40 \
    -c max_locks_per_transaction=512 -c fsync=off -c full_page_writes=off -c synchronous_commit=off -c wal_level=minimal \
    -c max_wal_senders=0 -c max_wal_size=1GB -c checkpoint_timeout=30min -c autovacuum=off \
    -c max_parallel_workers_per_gather=0 >> "$out/postgres.log" 2>&1 &
  pg_pid=$!
  local i=0
  until as_pg pg_isready -q -h "$socket"; do i=$((i + 1)); [ "$i" -le 600 ] || return 1; sleep .5; done
}

watch &
watch_pid=$!
event job start ",\"threads\":$threads,\"osm2pgsql_cache_mib\":$cache,\"shared_buffers_mib\":$shared,\"maintenance_work_mem_mib\":$maintenance,\"reserve_bytes\":$reserve"
rm -f "$out/stop-reason"

if [ -f "$out/done" ]; then event job already_complete; exit 0; fi

if [ ! -f "$out/source-verified" ]; then
  event source start
  printf '%s  %s\n' "$source_sha" "$source" | sha256sum --check --status
  printf '%s\n' "$source_sha" > "$out/source-verified"
  event source done
fi

# The last stage Nominatim reached decides where to continue. Anything before "Initialise tables" (the OSM file
# import) starts again from an empty cluster.
resume=''
if [ -f "$out/nominatim.log" ]; then
  if grep -q 'Post-process tables' "$out/nominatim.log"; then resume=db-postprocess
  elif grep -q 'Indexing places' "$out/nominatim.log"; then resume=indexing
  elif grep -q 'Initialise tables' "$out/nominatim.log"; then resume=load-data
  fi
fi
if [ -z "$resume" ]; then
  event initdb start
  rm -rf "$db" "$project"
  install -d -o postgres -g postgres -m 0750 "$db"
  as_pg "$pgbin/initdb" -D "$db" --auth=trust --locale=C.UTF-8 --encoding=UTF8 > "$out/initdb.log" 2>&1
  [ -f "$out/nominatim.log" ] && mv "$out/nominatim.log" "$out/nominatim.$(date +%s).log"
  event initdb done
fi
install -d -o postgres -g postgres -m 0750 "$project"
cat > "$project/.env" <<'ENV'
NOMINATIM_TOKENIZER=icu
NOMINATIM_IMPORT_STYLE=full
NOMINATIM_DATABASE_DSN=pgsql:host=/var/run/postgresql;dbname=nominatim;user=postgres
NOMINATIM_DATABASE_WEBUSER=www-data
NOMINATIM_REPLICATION_URL=
NOMINATIM_USE_US_TIGER_DATA=no
ENV
chown postgres:postgres "$project/.env"

start_postgres
if [ -z "$resume" ]; then
  as_pg psql -h "$socket" -d postgres -v ON_ERROR_STOP=1 -qc 'CREATE ROLE "www-data" LOGIN' > /dev/null
fi

event import start ",\"continue_at\":\"${resume:-none}\""
cd "$project"
args=(import --no-updates --offline --threads "$threads")
if [ -z "$resume" ]; then args+=(--osm-file "$source" --osm2pgsql-cache "$cache"); else args+=(--continue "$resume"); fi
# Nominatim's own stage lines are copied into stages.jsonl as they appear, so each stage has a start time.
as_pg nominatim "${args[@]}" >> "$out/nominatim.log" 2>&1 &
job_pid=$!
(tail -n0 -F "$out/nominatim.log" 2>/dev/null | while IFS= read -r line; do
  case "$line" in
    *'Importing OSM data file'*) event import-from-file start ;;
    *'Initialise tables'*) event load-data start ;;
    *'Calculate postcodes'*) event postcodes start ;;
    *'Indexing places'*) event indexing start ;;
    *'Post-process tables'*) event db-postprocess start ;;
    *'Recompute word counts'*) event word-counts start ;;
    *'Import completed successfully'*) event import nominatim_complete ;;
  esac
done) &
tail_pid=$!
set +e
wait "$job_pid"
status=$?
set -e
job_pid=''
kill "$tail_pid" 2>/dev/null || true
if [ "$status" != 0 ]; then event import failed ",\"exit_code\":$status"; exit "$status"; fi
event import done

event check start
as_pg nominatim admin --check-database >> "$out/nominatim.log" 2>&1
as_pg psql -h "$socket" -d nominatim -v ON_ERROR_STOP=1 -q -v source="$source_sha" -v recipe="$recipe_sha" <<'SQL'
CREATE TABLE IF NOT EXISTS maps_country_search_release(singleton boolean PRIMARY KEY CHECK(singleton),source_sha256 text NOT NULL,recipe_sha256 text NOT NULL);
INSERT INTO maps_country_search_release VALUES(true,:'source',:'recipe') ON CONFLICT(singleton) DO UPDATE SET source_sha256=EXCLUDED.source_sha256,recipe_sha256=EXCLUDED.recipe_sha256;
GRANT SELECT ON maps_country_search_release TO "www-data";
SQL
counts=$(as_pg psql -h "$socket" -d nominatim -At -c "SELECT json_build_object('placex_rows',(SELECT count(*) FROM placex),'pending_rows',(SELECT count(*) FROM placex WHERE indexed_status<>0),'search_name_rows',(SELECT count(*) FROM search_name),'database_bytes',pg_database_size('nominatim'))")
event check done ",\"counts\":$counts"
stop_postgres
event measure done ",\"db_directory_bytes\":$(du -sb "$db" | cut -f1)"
printf '%s\n' "$counts" > "$out/done"
