#!/bin/bash
# Build the type-ahead index of a retained REGION from its Nominatim dump, in one disposable container without network
# (LiquidGlassMapsUX P5.2). Never point it at the national dump: that build waits for user decision U3.
#
#   scripts/national/suggest_region.sh REGION_DIR BINARY IMAGE NEW_OUTPUT_DIR
#
#   REGION_DIR  holds manifest.json, search/index.dump and search/source.osm.pbf (.tools/regional/bengaluru/v1)
#   BINARY      cmd/maps-suggest-build for linux, built with CGO_ENABLED=0
#   IMAGE       the pinned Nominatim 5.3 image (config/deploy/national-search.json)
#
# Prints the build receipt: the index manifest (time, peak memory, size) and its SHA-256. The restored database carries
# no recipe of its own, so its marker names today's scripts/implementation/probe_real_region.py, the script that imports it.
set -euo pipefail
[ $# = 4 ] || { sed -n '2,12p' "$0"; exit 2; }
region=$(cd "$1" && pwd -P) binary=$(cd "$(dirname "$2")" && pwd -P)/$(basename "$2") image=$3 output=$4
root=$(cd "$(dirname "$0")/../.." && pwd -P)
[ ! -e "$output" ] || { echo 'the output exists' >&2; exit 2; }
sha() { python3 -c 'import hashlib,sys;print(hashlib.file_digest(open(sys.argv[1],"rb"),"sha256").hexdigest())' "$1"; }
pinned() { python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["files_sha256"][sys.argv[2]])' "$region/manifest.json" "$1"; }
for file in search/index.dump search/source.osm.pbf; do
  [ "$(sha "$region/$file")" = "$(pinned "$file")" ] || { echo "$file is not the pinned one" >&2; exit 3; }
done
source_sha=$(pinned search/source.osm.pbf) recipe_sha=$(sha "$root/scripts/implementation/probe_real_region.py")
mkdir -m 0700 "$output"
output=$(cd "$output" && pwd -P)
docker run --rm -i --network none --memory "${SUGGEST_MEMORY:-2g}" --cpus "${SUGGEST_CPUS:-2}" --entrypoint bash \
  -v "$region/search/index.dump:/in/index.dump:ro" -v "$binary:/in/maps-suggest-build:ro" -v "$output:/out" \
  "$image" -s -- "$source_sha" "$recipe_sha" <<'INSIDE'
set -euo pipefail
bin=/usr/lib/postgresql/16/bin socket=/var/run/postgresql
as_pg() { runuser -u postgres -- "$@" < /dev/null; }
install -d -o postgres -g postgres -m 0775 "$socket"
install -d -o postgres -g postgres -m 0700 /tmp/db
as_pg "$bin/initdb" -D /tmp/db --auth=trust --locale=C.UTF-8 --encoding=UTF8 > /dev/null
as_pg "$bin/pg_ctl" -D /tmp/db -l /tmp/db/log -o "-k $socket -c listen_addresses= -c fsync=off" -w start > /dev/null
as_pg psql -h "$socket" -qc 'CREATE ROLE "www-data" LOGIN'
as_pg "$bin/createdb" -h "$socket" nominatim
as_pg "$bin/pg_restore" -h "$socket" -d nominatim --no-owner --exit-on-error < /dev/null /in/index.dump
as_pg psql -h "$socket" -d nominatim -v ON_ERROR_STOP=1 -q \
  -c 'CREATE TABLE maps_country_search_release(singleton boolean PRIMARY KEY CHECK(singleton),source_sha256 text NOT NULL,recipe_sha256 text NOT NULL)' \
  -c "INSERT INTO maps_country_search_release VALUES(true,'$1','$2')" \
  -c 'GRANT SELECT ON maps_country_search_release TO "www-data"' -c 'ANALYZE'
/in/maps-suggest-build --socket "$socket" --source-sha256 "$1" --recipe-sha256 "$2" --output /out/index
INSIDE
