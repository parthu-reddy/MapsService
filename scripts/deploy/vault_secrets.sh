#!/bin/sh
# Populate Maps private values through OCI instance-principal authentication.
# With MAPS_SECRETS_CHECK=1 nothing is created or installed: it prints `differs:<file>` for each file a run would replace,
# never a value, and fails when a value is missing or unreadable.
set -eu
umask 077
: "${MAPS_VAULT_OCID:?set MAPS_VAULT_OCID}"
: "${MAPS_COMPARTMENT_OCID:?set MAPS_COMPARTMENT_OCID}"
: "${MAPS_KEY_OCID:?set MAPS_KEY_OCID}"
# The signed-in areas feature reads one postal coverage release (config/deploy/area-coverage.json, passed by stack.py).
: "${MAPS_AREAS_COVERAGE_RELEASE:?set MAPS_AREAS_COVERAGE_RELEASE}"
: "${MAPS_AREAS_COVERAGE_KIND:?set MAPS_AREAS_COVERAGE_KIND}"
case "$MAPS_AREAS_COVERAGE_RELEASE" in
  [0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f]-[0-9a-f][0-9a-f][0-9a-f][0-9a-f]-[0-9a-f][0-9a-f][0-9a-f][0-9a-f]-[0-9a-f][0-9a-f][0-9a-f][0-9a-f]-[0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f]) ;;
  *) echo invalid_areas_coverage_release >&2; exit 1 ;;
esac
case "$MAPS_AREAS_COVERAGE_KIND" in synthetic|admitted) ;; *) echo invalid_areas_coverage_kind >&2; exit 1 ;; esac
ROOT=${1:-/opt/maps/runtime/private}
CHECK=${MAPS_SECRETS_CHECK:-}
mkdir -p "$ROOT"
chmod 0700 "$ROOT"
stage=$(mktemp -d "$ROOT/.vault.XXXXXX")
trap 'wait; rm -rf "$stage"' EXIT HUP INT TERM  # wait first: no fetch job may still be writing into the stage
fetch() { # fetch <secret-ocid> <private-filename>
  case "$1" in ocid1.vaultsecret.*) ;; *) printf 'missing secret: %s\n' "$2" >&2; exit 1 ;; esac  # OCI Vault secret OCID form
  encoded=$(oci secrets secret-bundle get --secret-id "$1" --auth instance_principal --query 'data."secret-bundle-content".content' --raw-output)
  case "$encoded" in ''|None|null) printf 'empty secret: %s\n' "$2" >&2; exit 1 ;; esac
  printf '%s' "$encoded" | base64 -d > "$stage/$2" 2>/dev/null || { printf 'undecodable secret: %s\n' "$2" >&2; exit 1; }
  [ -s "$stage/$2" ] || { printf 'empty secret: %s\n' "$2" >&2; exit 1; }
  chmod 0600 "$stage/$2"
}
hex64() { # Passwords are interpolated into SQL literals, DSNs and env files: only the generated 64-hex form is accepted.
  value=$(cat "$stage/$1")
  case "$value" in *[!0-9a-f]*|'') printf 'bad secret format: %s\n' "$1" >&2; exit 1 ;; esac
  [ "${#value}" -eq 64 ] || { printf 'bad secret format: %s\n' "$1" >&2; exit 1; }
}
ensure() { # ensure <vault-name>: absent values are generated on the VM, never sent from a laptop.
  id=$(oci vault secret list --compartment-id "$MAPS_COMPARTMENT_OCID" --vault-id "$MAPS_VAULT_OCID" --name "$1" --lifecycle-state ACTIVE --all --auth instance_principal --query 'data[0].id' --raw-output)
  if [ "$id" = None ] || [ -z "$id" ]; then
    [ "$CHECK" != 1 ] || { printf 'absent secret: %s\n' "$1" >&2; exit 1; }
    case "$1" in
      maps-relay-aes-key) value=$(openssl rand 32 | base64 -w0 | tr '+/' '-_' | tr -d '=\n' | base64 -w0) ;;
      maps-security-journal-key) value=$(openssl rand 32 | base64 -w0) ;;
      *) value=$(openssl rand -hex 32 | base64 -w0) ;;
    esac
    oci vault secret create-base64 --compartment-id "$MAPS_COMPARTMENT_OCID" --vault-id "$MAPS_VAULT_OCID" --key-id "$MAPS_KEY_OCID" \
      --secret-name "$1" --secret-content-content "$value" --secret-content-stage CURRENT --auth instance_principal --query 'data.id' --raw-output >/dev/null
    id=None
    for attempt in 1 2 3 4 5 6 7 8 9 10; do
      id=$(oci vault secret list --compartment-id "$MAPS_COMPARTMENT_OCID" --vault-id "$MAPS_VAULT_OCID" --name "$1" --lifecycle-state ACTIVE --all --auth instance_principal --query 'data[0].id' --raw-output)
      [ "$id" != None ] && [ -n "$id" ] && break
      sleep 1
    done
  fi
  printf '%s' "$id"
}
one() { # one <vault-name> <private-filename>: a job of its own, so `exit 1` in ensure, fetch or hex64 ends only it
  id=$(ensure "$1")
  fetch "$id" "$2"
  case "$1" in maps-relay-aes-key|maps-security-journal-key) ;; *) hex64 "$2" ;; esac
}
collect() { # collect <pid>...: wait for every job, then fail if any did (set -e does not see a background failure)
  status=0
  for pid in "$@"; do wait "$pid" || status=$?; done
  [ "$status" = 0 ] || exit "$status"
}
# Names are resolved by the OCI CLI from the explicit Vault and compartment. Four at a time: each value costs two or
# more CLI calls. Relay AES and journal keys are binary; the relay DSN is derived only on the VM.
pids=""
running=0
for pair in \
  maps-store-password:store_password \
  maps-database-password:database_password \
  maps-relay-password:relay_password \
  maps-client-key-secret:client_key_secret \
  maps-martin-password:martin_password \
  maps-areas-password:areas_password \
  maps-relay-aes-key:relay-aes-key \
  maps-security-journal-key:security-journal-key
 do
  one "${pair%%:*}" "${pair#*:}" &
  pids="$pids $!"
  running=$((running + 1))
  [ "$running" -lt 4 ] || { collect $pids; pids=""; running=0; }
done
collect $pids
# The relay contract is 32 key bytes as unpadded Base64URL. A Vault value in standard or URL alphabet, padded or not,
# is decoded to its bytes and re-encoded; anything that is not exactly 32 bytes is refused.
relay_key=$(tr '_-' '/+' < "$stage/relay-aes-key" | tr -d '=')
case "$relay_key" in ''|*[!A-Za-z0-9+/]*) echo invalid_relay_key_encoding >&2; exit 1 ;; esac
case $((${#relay_key} % 4)) in 2) relay_key="$relay_key==" ;; 3) relay_key="$relay_key=" ;; esac
printf '%s' "$relay_key" | base64 -d > "$stage/relay-raw" 2>/dev/null || { echo invalid_relay_key_encoding >&2; exit 1; }
[ "$(wc -c < "$stage/relay-raw" | tr -d ' ')" -eq 32 ] || { echo invalid_relay_key_length >&2; exit 1; }
base64 -w0 < "$stage/relay-raw" | tr '+/' '-_' | tr -d '=\n' > "$stage/relay-aes-key"
rm -f "$stage/relay-raw"
printf 'postgres://relay_runtime:%s@database:5432/maps?sslmode=verify-full&sslrootcert=/run/maps/database-ca.pem' "$(cat "$stage/relay_password")" > "$stage/relay-dsn"
chmod 0600 "$stage/relay-dsn"
# The edge's signed-in areas: its own login (stack.py creates areas_runtime), verified TLS, and the coverage release.
printf 'postgres://areas_runtime:%s@database:5432/maps?sslmode=verify-full&sslrootcert=/run/maps/database-ca.pem' "$(cat "$stage/areas_password")" > "$stage/areas-dsn"
printf '{"version":1,"mode":"%s","database_file":"/run/maps/areas-dsn","coverage_release":"%s"}' "$MAPS_AREAS_COVERAGE_KIND" "$MAPS_AREAS_COVERAGE_RELEASE" > "$stage/areas-config.json"
chmod 0600 "$stage/areas-dsn" "$stage/areas-config.json"
chmod 0400 "$stage/database_password"
# Martin verifies the database's certificate and name: verify-full here, its CA in martin.national.yaml (ssl_root_cert).
printf 'MAPS_GATEWAY_TLS_KEY_STORE_PASSWORD=%s\nMAPS_GATEWAY_CLIENT_KEY_SECRET=%s\nMAPS_MARTIN_DSN=postgres://martin_runtime:%s@database:5432/maps?sslmode=verify-full\n' \
  "$(cat "$stage/store_password")" "$(cat "$stage/client_key_secret")" "$(cat "$stage/martin_password")" > "$stage/secrets.env"
chmod 0600 "$stage/secrets.env"
files="store_password database_password relay_password client_key_secret martin_password areas_password relay-aes-key security-journal-key relay-dsn areas-dsn areas-config.json secrets.env"
if [ "$CHECK" = 1 ]; then
  for file in $files; do cmp -s "$stage/$file" "$ROOT/$file" || echo "differs:$file"; done
  exit 0
fi
for file in $files; do
  if [ -f "$ROOT/$file" ] && cmp -s "$stage/$file" "$ROOT/$file"; then :; else mv "$stage/$file" "$ROOT/$file"; fi
done
# Owner and mode go on the installed file: an unchanged value is not moved, so a stage-only chown never reaches it
# (5 December 2026: the uid change 999 -> 70 left the existing file owned by 999 and stack.py secrets --check failed).
chmod 0400 "$ROOT/database_password"
chown 70:0 "$ROOT/database_password"  # postgres in deploy/Dockerfile.postgis (Alpine)
