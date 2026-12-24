#!/bin/bash
# The national address/POI search engine (Phase 12): PostgreSQL on the sealed Nominatim build plus the Nominatim API
# under gunicorn. Runs as the image's postgres user (uid 100) with a read-only root; the database directory is the
# only writable mount and the socket lives in /tmp. It refuses to serve a database whose marker (written by
# scripts/deploy/national_search_build.sh) names another source or recipe than the sealed manifest the release
# service pins (/search/manifest.json, scripts/deploy/national_search.py seal).
set -euo pipefail
pg=/usr/lib/postgresql/16/bin
log() { printf '{"operation":"nominatim_serve","stage":"%s","event":"%s"%s}\n' "$1" "$2" "${3:-}"; }

"$pg/postgres" -D /data/db -k /tmp -c listen_addresses= -c shared_buffers="${MAPS_SEARCH_SHARED_BUFFERS:-512MB}" \
  -c effective_cache_size="${MAPS_SEARCH_CACHE_SIZE:-2GB}" -c work_mem=16MB -c max_connections=40 \
  -c autovacuum=off -c max_parallel_workers_per_gather=0 -c jit=off -c logging_collector=off &
pg_pid=$!
api_pid=''
stop() {
  [ -n "$api_pid" ] && kill -TERM "$api_pid" 2>/dev/null && wait "$api_pid" 2>/dev/null
  "$pg/pg_ctl" -D /data/db -m fast -w stop > /dev/null 2>&1 || true
  exit "${1:-0}"
}
trap 'stop 0' TERM INT

i=0
until "$pg/pg_isready" -q -h /tmp; do
  i=$((i + 1))
  kill -0 "$pg_pid" 2>/dev/null || { log database exited ',"error_kind":"database_exited"'; exit 1; }
  [ "$i" -le 600 ] || { log database timeout ',"error_kind":"database_start_timeout"'; exit 1; }
  sleep .5
done
expected=$(python3 -c 'import json;m=json.load(open("/search/manifest.json"));print(m["source_sha256"],m["recipe_sha256"])')
actual=$("$pg/psql" -h /tmp -d nominatim -At -F ' ' -c 'SELECT source_sha256,recipe_sha256 FROM maps_country_search_release WHERE singleton' 2>/dev/null || true)
if [ "$expected" != "$actual" ]; then
  log identity refused ',"error_kind":"search_index_identity_mismatch"'
  "$pg/pg_ctl" -D /data/db -m fast -w stop > /dev/null 2>&1 || true
  exit 3
fi
log identity verified

# How far `warm` below is: loading, finished or failed. /tmp is empty at every container start. A deploy waits for it
# (stack.py search_loaded). The health check does not: the release service waits for a healthy search, so the whole map
# would stay away while the files load, about 100 s, and searches do work meanwhile, only slower.
search_files=/tmp/search-files
echo loading > "$search_files"

cd /tmp
gunicorn --bind 0.0.0.0:8080 --workers "${MAPS_SEARCH_WORKERS:-2}" --worker-class uvicorn.workers.UvicornWorker \
  --timeout 30 --graceful-timeout 20 --worker-tmp-dir /tmp --no-control-socket nominatim_api.server.falcon.server:run_wsgi &
api_pid=$!
log api started

# Read the files that a search needs into memory now. On the server's network disk each block read alone takes 0.4 ms, so
# the first search for a name of common words needed up to 3 s, the gateway's limit; from memory it takes 0.1 s. This runs
# beside the service, smallest gain last: the word lists and indexes, then the search rows, then the places themselves.
warm() {
  local started=$SECONDS relation path bytes=0 size
  for relation in word idx_word_word_token idx_word_full_word idx_search_name_name_vector idx_search_name_nameaddress_vector \
    idx_search_name_place_id idx_place_id idx_place_addressline_place_id idx_placex_geometry search_name placex; do
    path=$("$pg/psql" -h /tmp -d nominatim -At -c "SELECT pg_relation_filepath('$relation')" 2>/dev/null) || path=''
    if [ -z "$path" ] || ! size=$(cat "/data/db/$path" $(compgen -G "/data/db/$path.[0-9]*" || true) 2>/dev/null | wc -c); then
      log warm failed ",\"relation\":\"$relation\",\"error_kind\":\"relation_unreadable\""
      echo failed > "$search_files"
      return
    fi
    bytes=$((bytes + size))
  done
  log warm finished ",\"bytes\":$bytes,\"seconds\":$((SECONDS - started))"
  echo finished > "$search_files"
}
warm &
wait -n "$pg_pid" "$api_pid" || true
log engine exited ',"error_kind":"engine_process_exited"'
stop 1
