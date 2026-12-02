#!/bin/sh
# Populate Maps private values through OCI instance-principal authentication.
set -eu
umask 077
: "${MAPS_VAULT_OCID:?set MAPS_VAULT_OCID}"
: "${MAPS_COMPARTMENT_OCID:?set MAPS_COMPARTMENT_OCID}"
: "${MAPS_KEY_OCID:?set MAPS_KEY_OCID}"
ROOT=${1:-/opt/maps/runtime/private}
mkdir -p "$ROOT"
chmod 0700 "$ROOT"
stage=$(mktemp -d "$ROOT/.vault.XXXXXX")
trap 'rm -rf "$stage"' EXIT HUP INT TERM
fetch() { # fetch <vault-name> <private-filename>
  encoded=$(oci secrets secret-bundle get --secret-id "$1" --auth instance_principal --query 'data."secret-bundle-content".content' --raw-output)
  printf '%s' "$encoded" | base64 -d > "$stage/$2"
  [ -s "$stage/$2" ] || { printf 'empty secret: %s\n' "$2" >&2; exit 1; }
  chmod 0600 "$stage/$2"
}
ensure() { # ensure <vault-name>: absent values are generated on the VM, never sent from a laptop.
  id=$(oci vault secret list --compartment-id "$MAPS_COMPARTMENT_OCID" --vault-id "$MAPS_VAULT_OCID" --name "$1" --lifecycle-state ACTIVE --auth instance_principal --query 'data[0].id' --raw-output)
  if [ "$id" = None ] || [ -z "$id" ]; then
    case "$1" in
      maps-relay-aes-key) value=$(openssl rand 32 | base64 -w0 | base64 -w0) ;;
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
# Names are resolved by the OCI CLI from the explicit Vault and compartment.
for pair in \
  maps-store-password:store_password \
  maps-database-password:database_password \
  maps-relay-password:relay_password \
  maps-identity-db-password:identity_db_password \
  maps-hmac-secret:hmac_secret \
  maps-auction-secret:auction_secret \
  maps-client-key-secret:client_key_secret
 do
  name=${pair%%:*}; file=${pair#*:}
  id=$(ensure "$name")
  [ "$id" != None ] && [ -n "$id" ] || { printf 'missing secret: %s\n' "$name" >&2; exit 1; }
  fetch "$id" "$file"
done
# Relay AES and journal keys are binary; the relay DSN is derived only on the VM.
ensure maps-relay-aes-key > "$stage/relay-id"
ensure maps-security-journal-key > "$stage/journal-id"
fetch "$(cat "$stage/relay-id")" relay-aes-key
fetch "$(cat "$stage/journal-id")" security-journal-key
# The relay contract uses unpadded Base64URL; the Vault text value uses conventional padded Base64.
relay_key=$(cat "$stage/relay-aes-key")
if [ "${#relay_key}" -ne 43 ]; then
  relay_key=$(printf '%s' "$relay_key" | base64 -d 2>/dev/null | base64 -w0 | tr '+/' '-_' | tr -d '=')
fi
case "$relay_key" in
  ''|*[!A-Za-z0-9_-]*) echo invalid_relay_key_encoding >&2; exit 1 ;;
esac
[ "${#relay_key}" -eq 43 ] || { echo invalid_relay_key_encoding >&2; exit 1; }
printf '%s' "$relay_key" > "$stage/relay-aes-key"
printf 'postgres://relay_runtime:%s@database:5432/maps?sslmode=verify-full&sslrootcert=/run/maps/database-ca.pem' "$(cat "$stage/relay_password")" > "$stage/relay-dsn"
chmod 0600 "$stage/relay-dsn"
chmod 0400 "$stage/database_password"
chown 999:0 "$stage/database_password"
for file in store_password database_password relay_password identity_db_password hmac_secret auction_secret client_key_secret relay-aes-key security-journal-key relay-dsn; do
  if [ -f "$ROOT/$file" ] && cmp -s "$stage/$file" "$ROOT/$file"; then :; else mv "$stage/$file" "$ROOT/$file"; fi
done
printf 'MAPS_GATEWAY_TLS_KEY_STORE_PASSWORD=%s\nMAPS_GATEWAY_CLIENT_KEY_SECRET=%s\nMAPS_LOCAL_STORE_PASSWORD=%s\nMAPS_LOCAL_IDENTITY_DB_PASSWORD=%s\nMAPS_LOCAL_IDENTITY_HMAC_SECRET=%s\nMAPS_LOCAL_AUCTION_TOKEN_SECRET=%s\n' \
  "$(cat "$ROOT/store_password")" "$(cat "$ROOT/client_key_secret")" "$(cat "$ROOT/store_password")" \
  "$(cat "$ROOT/identity_db_password")" "$(cat "$ROOT/hmac_secret")" "$(cat "$ROOT/auction_secret")" > "$stage/secrets.env"
chmod 0600 "$stage/secrets.env"
if [ -f "$ROOT/secrets.env" ] && cmp -s "$stage/secrets.env" "$ROOT/secrets.env"; then :; else mv "$stage/secrets.env" "$ROOT/secrets.env"; fi
