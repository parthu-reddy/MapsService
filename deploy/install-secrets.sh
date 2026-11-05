#!/bin/sh
# Runs once before the stack starts. Docker bind mounts keep the host's owner, and each service runs as its own user and
# refuses key files others can read, so copy each file into that service's volume with the owner and mode it needs.
set -eu
place() { owner="$1"; target="$2"; shift 2; for file in "$@"; do install -D -o "$owner" -g "$owner" -m 0400 "/source/$file" "$target/$file"; done; }
# 65532: the Maps application image (deploy/Dockerfile.app).
place 65532 /edge java-adapter.json identity-ca.pem edge-client.pem edge-client-key.pem relay-dsn relay-aes-key \
  edge-server.pem edge-server-key.pem gateway-ca.pem database-ca.pem
# 1000: the spring user created by the ApiGateway and IdentityService Dockerfiles.
place 1000 /gateway gateway-client.p12 edge-ca.pem
# 999: the postgres user of the database image.
place 999 /database database-server.pem database-server-key.pem
# Only compose.local-identity.json mounts this.
if [ -d /identity ]; then
  place 1000 /identity identity-server.p12 identity-trust.p12 identity-signing-key.pem identity-verify-key.pem
fi
