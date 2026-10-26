#!/bin/bash
# Fixed native tooling in an owned, network-disabled Nominatim container.
set -euo pipefail
mode="$1"; output="$2"; work="$3"; input="$4"; resources="$5"; job="$6"; source_sha="$7"
test "${MAPS_SEARCH_FIXTURE:-}" = owned-disposable
test "$mode" = import || test "$mode" = restore
test ! -e "$work/db"
id nominatim >/dev/null 2>&1 || useradd -m nominatim
mkdir -p "$work" /var/run/postgresql
chmod 755 /var/run/postgresql
chown nominatim:nominatim /var/run/postgresql
cat > "$work/.env" <<'ENV'
NOMINATIM_TOKENIZER=icu
NOMINATIM_IMPORT_STYLE=full
NOMINATIM_DATABASE_DSN=pgsql:host=/var/run/postgresql;dbname=nominatim;user=nominatim
NOMINATIM_REPLICATION_URL=
NOMINATIM_USE_US_TIGER_DATA=no
NOMINATIM_QUERY_TIMEOUT=3
NOMINATIM_REQUEST_TIMEOUT=4
ENV
if [ "$mode" = import ]; then cp "$input/source.osm.pbf" "$work/source.osm.pbf"; else cp "$input/index.dump" "$work/index.dump"; fi
chown -R nominatim:nominatim "$work"
cd "$work"
exec 2> "$work/native.log"
printf postgres > "$output/native-stage"
runuser -u nominatim -- /usr/lib/postgresql/16/bin/initdb -D "$work/db" --auth=trust --locale=C.UTF-8 > "$work/initdb.log" 2>&1
runuser -u nominatim -- /usr/lib/postgresql/16/bin/postgres -D "$work/db" -k /var/run/postgresql -c listen_addresses= -c shared_buffers=64MB -c maintenance_work_mem=64MB -c work_mem=8MB -c max_connections=20 -c max_locks_per_transaction=512 -c max_parallel_workers_per_gather=0 > "$work/postgres.log" 2>&1 &
pg_pid=$!
cleanup() {
 if [ -n "${api_pid:-}" ]; then kill "$api_pid" 2>/dev/null || true; fi
 runuser -u nominatim -- /usr/lib/postgresql/16/bin/pg_ctl -D "$work/db" -m immediate -w stop >/dev/null 2>&1 || true
 wait "$pg_pid" 2>/dev/null || true
}
trap cleanup EXIT
for i in {1..100}; do
 if runuser -u nominatim -- pg_isready -q -h /var/run/postgresql; then break; fi
 sleep .1
done
runuser -u nominatim -- psql -h /var/run/postgresql -d postgres -v ON_ERROR_STOP=1 -c 'CREATE ROLE "www-data" LOGIN' >/dev/null
cd "$work"
if [ "$mode" = import ]; then
 printf import > "$output/native-stage"
 runuser -u nominatim -- nominatim import --osm-file "$work/source.osm.pbf" --threads 1 --osm2pgsql-cache 16
 printf index > "$output/native-stage"
 runuser -u nominatim -- nominatim index --threads 1
 runuser -u nominatim -- nominatim admin --check-database
 runuser -u nominatim -- nominatim freeze
 runuser -u nominatim -- psql -h /var/run/postgresql -d nominatim -v ON_ERROR_STOP=1 -v job="$job" -v source="$source_sha" <<'SQL'
CREATE TABLE maps_search_job_release(singleton boolean PRIMARY KEY CHECK(singleton),job_key text NOT NULL,source_sha256 text NOT NULL);
INSERT INTO maps_search_job_release VALUES(true,:'job',:'source');
GRANT SELECT ON maps_search_job_release TO "www-data";
SQL
else
 runuser -u nominatim -- createdb -h /var/run/postgresql nominatim
 runuser -u nominatim -- pg_restore --exit-on-error --no-owner --host=/var/run/postgresql --dbname=nominatim "$work/index.dump"
fi
runuser -u nominatim -- nominatim refresh --functions
runuser -u nominatim -- psql -h /var/run/postgresql -d nominatim -v ON_ERROR_STOP=1 -c 'GRANT EXECUTE ON FUNCTION pg_control_system() TO "www-data"' >/dev/null
printf qa > "$output/native-stage"
runuser -u nominatim -- nominatim serve --server 127.0.0.1:8080 --threads 1 > "$work/api.log" 2>&1 &
api_pid=$!
python3 "$resources/job-check.py" "$output/canaries.json" "$job" "$source_sha" > "$output/native-proof.json"
if [ "$mode" = import ]; then
 printf snapshot > "$output/native-stage"
 runuser -u nominatim -- pg_dump --host=/var/run/postgresql --format=custom --no-owner nominatim > "$output/index.dump"
fi
printf shutdown > "$output/native-stage"
