#!/bin/sh
# Create and renew Maps internal certificates without exporting the CA key.
set -eu
umask 077
ROOT=${1:-/opt/maps/runtime/private}
DAYS=${2:-365}
RENEW=${3:-30}
STORE_PASSWORD=$(cat "$ROOT/store_password")
export STORE_PASSWORD
mkdir -p "$ROOT/ca"
chmod 0700 "$ROOT" "$ROOT/ca"
if [ ! -f "$ROOT/ca/key.pem" ]; then
  stage=$(mktemp -d "$ROOT/ca/.new.XXXXXX")
  openssl req -x509 -newkey rsa:2048 -nodes -keyout "$stage/key.pem" -subj /CN=maps-internal-ca -days "$DAYS" -sha256 \
    -addext basicConstraints=critical,CA:TRUE -addext keyUsage=critical,keyCertSign,cRLSign \
    -addext subjectKeyIdentifier=hash -out "$stage/ca.pem"
  chmod 0400 "$stage/key.pem"
  chmod 0644 "$stage/ca.pem"
  mv "$stage/key.pem" "$ROOT/ca/key.pem"
  mv "$stage/ca.pem" "$ROOT/ca.pem"
  rm -rf "$stage"
fi
chmod 0400 "$ROOT/ca/key.pem"
renew=0
for cert in edge-client edge-server database-server gateway-client identity-server; do
  if [ ! -f "$ROOT/$cert.pem" ] || ! openssl x509 -checkend "$((RENEW*86400))" -noout -in "$ROOT/$cert.pem" >/dev/null 2>&1; then renew=1; fi
done
[ "$renew" = 1 ] || exit 0
stage=$(mktemp -d "$ROOT/.ca.XXXXXX")
trap 'rm -rf "$stage"' EXIT HUP INT TERM
leaf() { # leaf <name> <SAN>
  printf 'basicConstraints=critical,CA:FALSE\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid,issuer\nsubjectAltName=%s\nextendedKeyUsage=serverAuth,clientAuth\nkeyUsage=critical,digitalSignature\n' "$2" > "$stage/$1.ext"
  openssl req -new -newkey rsa:2048 -nodes -keyout "$stage/$1-key.pem" -subj "/CN=$1" -out "$stage/$1.csr"
  openssl x509 -req -in "$stage/$1.csr" -CA "$ROOT/ca.pem" -CAkey "$ROOT/ca/key.pem" -CAcreateserial -days "$DAYS" -sha256 \
    -extfile "$stage/$1.ext" -out "$stage/$1.pem"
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
keytool -importcert -noprompt -alias maps-internal-ca -file "$ROOT/ca.pem" -storetype PKCS12 -keystore "$stage/identity-trust.p12" -storepass "$STORE_PASSWORD"
if [ ! -f "$ROOT/identity-signing-key.pem" ]; then
  openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out "$stage/identity-signing-key.pem"
  openssl pkey -in "$stage/identity-signing-key.pem" -pubout -out "$stage/identity-verify-key.pem"
fi
for name in identity-ca gateway-ca edge-ca database-ca; do cp "$ROOT/ca.pem" "$stage/$name.pem"; done
for file in edge-client.pem edge-client-key.pem edge-server.pem edge-server-key.pem database-server.pem database-server-key.pem \
  gateway-client.pem gateway-client.p12 identity-server.pem identity-server.p12 identity-trust.p12 identity-ca.pem gateway-ca.pem edge-ca.pem database-ca.pem; do
  chmod 0600 "$stage/$file"
  mv "$stage/$file" "$ROOT/$file"
done
for file in identity-signing-key.pem identity-verify-key.pem; do
  if [ -f "$stage/$file" ]; then chmod 0600 "$stage/$file"; mv "$stage/$file" "$ROOT/$file"; fi
done
