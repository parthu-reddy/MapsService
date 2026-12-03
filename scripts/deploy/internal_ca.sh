#!/bin/sh
# Create and renew Maps internal certificates on the VM without exporting the CA key.
#   internal_ca.sh <private dir> <leaf days> <renew days> <CA days>
# The CA outlives every leaf it signs: it is rotated (new key, new certificate) when it is missing, does not match its
# key, or would expire before a freshly issued leaf plus the renewal window. Leaves and stores are reissued when any is
# missing, near expiry, not signed by the current CA, or unreadable with the current store password (a rotated Vault
# value). Each set of outputs is staged and moved into place, so a failed run leaves the previous set.
set -eu
umask 077
ROOT=${1:-/opt/maps/runtime/private}
DAYS=${2:-365}
RENEW=${3:-30}
CA_DAYS=${4:-3650}
stage=""
castage=""
trap 'rm -rf "$stage" "$castage"' EXIT HUP INT TERM
[ "$CA_DAYS" -gt $((DAYS + RENEW)) ] || { echo "ca_days_must_exceed_leaf_days_plus_renew" >&2; exit 2; }
STORE_PASSWORD=$(cat "$ROOT/store_password")
export STORE_PASSWORD
mkdir -p "$ROOT/ca"
chmod 0700 "$ROOT" "$ROOT/ca"

ca_valid() {
  [ -f "$ROOT/ca/key.pem" ] && [ -f "$ROOT/ca.pem" ] || return 1
  openssl x509 -checkend "$(((DAYS + RENEW) * 86400))" -noout -in "$ROOT/ca.pem" >/dev/null 2>&1 || return 1
  [ "$(openssl x509 -noout -pubkey -in "$ROOT/ca.pem")" = "$(openssl pkey -pubout -in "$ROOT/ca/key.pem")" ]
}

renew=0
if ! ca_valid; then
  castage=$(mktemp -d "$ROOT/ca/.new.XXXXXX")
  openssl req -x509 -newkey rsa:3072 -nodes -keyout "$castage/key.pem" -subj /CN=maps-internal-ca -days "$CA_DAYS" -sha256 \
    -addext basicConstraints=critical,CA:TRUE,pathlen:0 -addext keyUsage=critical,keyCertSign,cRLSign \
    -addext subjectKeyIdentifier=hash -out "$castage/ca.pem" 2>/dev/null
  chmod 0400 "$castage/key.pem"
  chmod 0644 "$castage/ca.pem"
  mv -f "$castage/key.pem" "$ROOT/ca/key.pem"
  mv -f "$castage/ca.pem" "$ROOT/ca.pem"
  renew=1
fi
chmod 0400 "$ROOT/ca/key.pem"

for cert in edge-client edge-server database-server gateway-client identity-server; do
  [ -f "$ROOT/$cert.pem" ] \
    && openssl x509 -checkend "$((RENEW * 86400))" -noout -in "$ROOT/$cert.pem" >/dev/null 2>&1 \
    && openssl verify -CAfile "$ROOT/ca.pem" "$ROOT/$cert.pem" >/dev/null 2>&1 || renew=1
done
for store in gateway-client identity-server identity-trust; do
  openssl pkcs12 -in "$ROOT/$store.p12" -noout -passin env:STORE_PASSWORD >/dev/null 2>&1 || renew=1
done
for name in identity-ca gateway-ca edge-ca database-ca; do
  cmp -s "$ROOT/ca.pem" "$ROOT/$name.pem" || renew=1
done
[ "$renew" = 1 ] || exit 0

stage=$(mktemp -d "$ROOT/.ca.XXXXXX")
leaf() { # leaf <name> <SAN>
  printf 'basicConstraints=critical,CA:FALSE\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid,issuer\nsubjectAltName=%s\nextendedKeyUsage=serverAuth,clientAuth\nkeyUsage=critical,digitalSignature\n' "$2" > "$stage/$1.ext"
  openssl req -new -newkey rsa:2048 -nodes -keyout "$stage/$1-key.pem" -subj "/CN=$1" -out "$stage/$1.csr" 2>/dev/null
  openssl x509 -req -in "$stage/$1.csr" -CA "$ROOT/ca.pem" -CAkey "$ROOT/ca/key.pem" -CAcreateserial -CAserial "$stage/ca.srl" \
    -days "$DAYS" -sha256 -extfile "$stage/$1.ext" -out "$stage/$1.pem" 2>/dev/null
}
leaf edge-client URI:spiffe://maps.local/edge
leaf edge-server DNS:edge
leaf database-server DNS:database
leaf gateway-client URI:spiffe://maps.local/gateway
leaf identity-server DNS:identity,DNS:localhost
openssl pkcs12 -export -inkey "$stage/gateway-client-key.pem" -in "$stage/gateway-client.pem" -certfile "$ROOT/ca.pem" \
  -name gateway-client -out "$stage/gateway-client.p12" -passout env:STORE_PASSWORD -keypbe AES-256-CBC -certpbe AES-256-CBC -macalg sha256
openssl pkcs12 -export -inkey "$stage/identity-server-key.pem" -in "$stage/identity-server.pem" -certfile "$ROOT/ca.pem" \
  -name identity-server -out "$stage/identity-server.p12" -passout env:STORE_PASSWORD -keypbe AES-256-CBC -certpbe AES-256-CBC -macalg sha256
# :env keeps the store password out of the process list.
keytool -importcert -noprompt -alias maps-internal-ca -file "$ROOT/ca.pem" -storetype PKCS12 -keystore "$stage/identity-trust.p12" \
  -storepass:env STORE_PASSWORD >/dev/null 2>&1
if [ ! -f "$ROOT/identity-signing-key.pem" ]; then
  openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out "$stage/identity-signing-key.pem"
  openssl pkey -in "$stage/identity-signing-key.pem" -pubout -out "$stage/identity-verify-key.pem"
fi
for name in identity-ca gateway-ca edge-ca database-ca; do cp "$ROOT/ca.pem" "$stage/$name.pem"; done
for file in edge-client.pem edge-client-key.pem edge-server.pem edge-server-key.pem database-server.pem database-server-key.pem \
  gateway-client.pem gateway-client.p12 identity-server.pem identity-server.p12 identity-trust.p12 identity-ca.pem gateway-ca.pem edge-ca.pem database-ca.pem; do
  chmod 0600 "$stage/$file"
  mv -f "$stage/$file" "$ROOT/$file"
done
for file in identity-signing-key.pem identity-verify-key.pem; do
  if [ -f "$stage/$file" ]; then chmod 0600 "$stage/$file"; mv -f "$stage/$file" "$ROOT/$file"; fi
done
echo renewed
