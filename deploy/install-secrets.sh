#!/bin/sh
# Runs once before the stack starts. Docker bind mounts keep the host's owner, and each service runs as its own user and
# refuses key files others can read, so copy each file into that service's volume with the owner and mode it needs.
set -eu
place() { owner="$1"; target="$2"; shift 2; for file in "$@"; do install -D -o "$owner" -g "$owner" -m 0400 "/source/$file" "$target/$file"; done; }
# 65532: the Maps application image (deploy/Dockerfile.app).
place 65532 /edge java-adapter.json identity-ca.pem edge-client.pem edge-client-key.pem relay-dsn relay-aes-key \
  edge-server.pem edge-server-key.pem gateway-ca.pem database-ca.pem security-journal-key
# The edge's security journal (docs/development/RECOVERY-SECURITY-FENCE.md) lives on
# its own volume, never the database's; the edge appends to it as 65532.
if [ -d /journal ]; then
  chown 65532:65532 /journal
  chmod 0700 /journal
fi
# Optional private-area dependencies are a pair; a partial configuration fails.
# Remove stale optional files when the operator disables this feature.
rm -f /edge/areas-config.json /edge/areas-dsn
if [ -e /source/areas-config.json ] || [ -e /source/areas-dsn ]; then
  place 65532 /edge areas-config.json areas-dsn
fi
# Routing domain config/DSN are a pair. A selected road catalogue also needs its
# synthetic source manifest; it is never inferred from browser geometry.
rm -f /edge/routing-config.json /edge/routing-dsn /edge/routing-source-manifest.json
if [ -e /source/routing-config.json ] || [ -e /source/routing-dsn ]; then
  place 65532 /edge routing-config.json routing-dsn
  if [ -e /source/routing-source-manifest.json ]; then
    place 65532 /edge routing-source-manifest.json
  fi
fi
# Release and layer-catalogue administration config/DSN are a pair (internal/releaseadmin).
rm -f /edge/release-admin-config.json /edge/release-admin-dsn
if [ -e /source/release-admin-config.json ] || [ -e /source/release-admin-dsn ]; then
  place 65532 /edge release-admin-config.json release-admin-dsn
fi
# Optional immutable synthetic terrain grid, copied only to the edge reader.
rm -rf /edge/terrain
if [ -d /source/terrain ]; then
  place 65532 /edge terrain/config.json terrain/manifest.json terrain/raster.f32
fi
# Martin (65532) verifies the database's certificate with this CA (martin.national.yaml ssl_root_cert). Only the
# production compose file mounts /martin.
if [ -d /martin ]; then
  place 65532 /martin database-ca.pem
fi
# 1000: the spring user created by the ApiGateway and IdentityService Dockerfiles.
place 1000 /gateway gateway-client.p12 edge-ca.pem
# 70: the postgres user of the database image (deploy/Dockerfile.postgis, postgres:*-alpine).
place 70 /database database-server.pem database-server-key.pem
# Only compose.local-identity.json mounts this.
if [ -d /identity ]; then
  place 1000 /identity identity-server.p12 identity-trust.p12 identity-signing-key.pem identity-verify-key.pem
fi
