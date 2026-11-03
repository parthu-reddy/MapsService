#!/bin/bash
# Runs only in an owned, network-disabled, digest-pinned test container.
# The application and release validation are Go; this is native engine tooling.
set -euo pipefail
test "${MAPS_SEARCH_FIXTURE:-}" = owned-disposable
test -f /candidate/source.osm
mkdir -p /nominatim
id nominatim >/dev/null 2>&1 || useradd -m nominatim
cat > /nominatim/.env <<'ENV'
NOMINATIM_TOKENIZER=icu
NOMINATIM_IMPORT_STYLE=full
NOMINATIM_DATABASE_DSN=pgsql:dbname=nominatim;user=nominatim
NOMINATIM_REPLICATION_URL=
NOMINATIM_USE_US_TIGER_DATA=no
NOMINATIM_QUERY_TIMEOUT=3
NOMINATIM_REQUEST_TIMEOUT=4
ENV
chown -R nominatim:nominatim /nominatim
# Keep the database local to this container. Never invoke upstream auto-download
# or replication scripts, and never use an application's database or credentials.
if [ ! -f /nominatim/owned-initialized ]; then
  # The image contains a template cluster. Create a fresh cluster so every
  # owned candidate has its own real PostgreSQL system identifier.
  pg_dropcluster --stop 16 main
  pg_createcluster --locale C.UTF-8 16 main
  touch /nominatim/owned-initialized
fi
startup_options='-c listen_addresses= -c shared_buffers=64MB -c maintenance_work_mem=64MB -c work_mem=8MB -c max_connections=20 -c max_locks_per_transaction=512 -c max_parallel_workers_per_gather=0'
if [ "${MAPS_BUILD_ISOLATION_RATED:-}" = owned-disposable ]; then
  # Explicit bounded rated fixture: 16MiB WAL buffer fits inside the same2GiB
  # serving cap. Retain fsync/full-page writes and ordinary write durability.
  startup_options+=' -c wal_buffers=16MB -c synchronous_commit=on -c track_io_timing=on -c track_wal_io_timing=on'
fi
pg_ctlcluster 16 main start -o "$startup_options"
if [ ! -f /nominatim/roles-ready ]; then
  runuser -u postgres -- psql -v ON_ERROR_STOP=1 -c "CREATE ROLE nominatim SUPERUSER LOGIN"
  runuser -u postgres -- psql -v ON_ERROR_STOP=1 -c 'CREATE ROLE "www-data" LOGIN'
  touch /nominatim/roles-ready
fi
cd /nominatim
if [ -f /nominatim/index-ready ]; then
  : # Restart the same index; imports/replication never run on this branch.
else
  if [ "${1:-import}" = restore ]; then
    runuser -u nominatim -- createdb nominatim
    runuser -u nominatim -- pg_restore --exit-on-error --no-owner --dbname=nominatim /candidate/index.dump
    runuser -u nominatim -- psql -v ON_ERROR_STOP=1 nominatim -c 'GRANT EXECUTE ON FUNCTION pg_control_system() TO "www-data"'
  else
    runuser -u nominatim -- nominatim import --osm-file /candidate/source.osm --threads 1 --osm2pgsql-cache 16
    runuser -u nominatim -- nominatim index --threads 1
    runuser -u nominatim -- nominatim admin --check-database
    runuser -u nominatim -- nominatim freeze
  fi
  runuser -u nominatim -- nominatim refresh --functions
  touch /nominatim/index-ready
fi
exec runuser -u nominatim -- nominatim serve --server 127.0.0.1:8080 --threads 1
