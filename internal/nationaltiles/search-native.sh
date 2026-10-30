#!/bin/sh
# Fixed inactive native import. Only /output and explicit tmpfs mounts writable.
set -eu
threads="$1"; cache="$2"; shared="$3"; maintenance="$4"; source_sha="$5"; recipe_sha="$6"
as_pg() { setpriv --reuid=100 --regid=20 --clear-groups "$@"; }
chown 0:20 /output
chmod 0770 /output
mkdir /output/work
chmod 0770 /output/work
chown 100:20 /output/work
cp /profile/search.json /output/search.json
cat > /output/work/.env <<'ENV'
NOMINATIM_TOKENIZER=icu
NOMINATIM_IMPORT_STYLE=full
NOMINATIM_DATABASE_DSN=pgsql:host=/var/run/postgresql;dbname=nominatim;user=postgres
NOMINATIM_REPLICATION_URL=
NOMINATIM_USE_US_TIGER_DATA=no
NOMINATIM_QUERY_TIMEOUT=3
NOMINATIM_REQUEST_TIMEOUT=4
ENV
chmod 0640 /output/work/.env
chown 100:20 /output/work/.env
cp /input/source.osm.pbf /output/work/source.osm.pbf
printf '%s  %s\n' "$source_sha" /output/work/source.osm.pbf | sha256sum --check --status
chmod 0640 /output/work/source.osm.pbf
chown 100:20 /output/work/source.osm.pbf
pg_pid=; api_pid=
cleanup() {
 result=$?
 if [ -n "$api_pid" ]; then kill "$api_pid" 2>/dev/null || true; wait "$api_pid" 2>/dev/null || true; fi
 if [ -n "$pg_pid" ]; then
  as_pg /usr/lib/postgresql/16/bin/pg_ctl -D /output/work/db -m immediate -w stop >/dev/null 2>&1 || true
  wait "$pg_pid" 2>/dev/null || true
 fi
 if [ "$result" = 0 ]; then
  # A successful checked custom dump replaces only this fresh disposable DB.
  # Failed/interrupted work is retained. The snapshot and native QA remain.
  as_pg rm -rf /output/work
  printf '{"owned_work_removed":true,"snapshot_retained":true}\n' > /output/work-cleanup.json
 fi
 cat /sys/fs/cgroup/memory.peak > /output/memory-peak.txt
 cat /sys/fs/cgroup/memory.events > /output/memory-events.txt
 exit "$result"
}
trap cleanup EXIT
printf postgres > /output/native-stage
as_pg mkdir -m 0750 /output/work/db
as_pg /usr/lib/postgresql/16/bin/initdb -D /output/work/db --allow-group-access --auth=trust --locale=C.UTF-8
as_pg /usr/lib/postgresql/16/bin/postgres -D /output/work/db -k /var/run/postgresql -c listen_addresses= -c shared_buffers="${shared}MB" -c maintenance_work_mem="${maintenance}MB" -c work_mem=8MB -c max_connections=20 -c max_locks_per_transaction=512 -c max_parallel_workers_per_gather=0 > /output/postgres.log 2>&1 &
pg_pid=$!
i=0
until as_pg pg_isready -q -h /var/run/postgresql; do i=$((i+1)); test "$i" -le 100; sleep .1; done
as_pg psql -h /var/run/postgresql -d postgres -v ON_ERROR_STOP=1 -c 'CREATE ROLE "www-data" LOGIN'
cd /output/work
printf import > /output/native-stage
as_pg nominatim import --osm-file /output/work/source.osm.pbf --threads "$threads" --osm2pgsql-cache "$cache"
printf index > /output/native-stage
as_pg nominatim index --threads "$threads"
as_pg nominatim admin --check-database
as_pg nominatim freeze
as_pg psql -h /var/run/postgresql -d nominatim -v ON_ERROR_STOP=1 -v source="$source_sha" -v recipe="$recipe_sha" <<'SQL'
CREATE TABLE maps_country_search_release(singleton boolean PRIMARY KEY CHECK(singleton),source_sha256 text NOT NULL,recipe_sha256 text NOT NULL);
INSERT INTO maps_country_search_release VALUES(true,:'source',:'recipe');
GRANT SELECT ON maps_country_search_release TO "www-data";
GRANT EXECUTE ON FUNCTION pg_control_system() TO "www-data";
SQL
printf native_qa > /output/native-stage
as_pg nominatim serve --server 127.0.0.1:8080 --threads 1 > /output/api.log 2>&1 &
api_pid=$!
python3 - "$source_sha" "$recipe_sha" <<'PY'
import json,subprocess,sys,time,urllib.request
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
for attempt in range(100):
 try:
  with opener.open('http://127.0.0.1:8080/status?format=json',timeout=2) as response: raw=response.read(65537)
  if len(raw)>65536:raise RuntimeError('STATUS_LIMIT')
  status=json.loads(raw)
  if status.get('status')!=0 or status.get('software_version')!='5.3.2':raise RuntimeError('VERSION_OR_READINESS')
  break
 except OSError:time.sleep(.1)
else:raise RuntimeError('READINESS')
sql="SELECT json_build_object('source_sha256',r.source_sha256,'recipe_sha256',r.recipe_sha256,'database_system_id',c.system_identifier::text,'placex_rows',(SELECT count(*) FROM placex),'pending_rows',(SELECT count(*) FROM placex WHERE indexed_status<>0),'postgres_version_num',current_setting('server_version_num')::int) FROM maps_country_search_release r CROSS JOIN pg_control_system() c WHERE r.singleton"
p=subprocess.run(['setpriv','--reuid=100','--regid=20','--clear-groups','psql','-h','/var/run/postgresql','-d','nominatim','-At','-v','ON_ERROR_STOP=1','-c',sql],text=True,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=120)
if p.returncode:raise RuntimeError('NATIVE_DATABASE_CHECK')
proof=json.loads(p.stdout)
if proof['source_sha256']!=sys.argv[1] or proof['recipe_sha256']!=sys.argv[2] or proof['placex_rows']<1 or proof['pending_rows']!=0:raise RuntimeError('INDEX_SOURCE_OR_STATE')
proof.update(native_version='5.3.2',frozen=True)
with open('/output/native-proof.json','x') as out:json.dump(proof,out)
PY
printf snapshot > /output/native-stage
as_pg pg_dump --host=/var/run/postgresql --format=custom --no-owner nominatim > /output/index.dump
pg_restore --list /output/index.dump > /dev/null
sha256sum /output/index.dump | cut -d ' ' -f 1 > /output/native-snapshot.sha256
printf shutdown > /output/native-stage
