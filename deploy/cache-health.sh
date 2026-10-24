#!/bin/sh
set -eu
VALKEYCLI_AUTH="$(cat /run/secrets/cache_password)"
export VALKEYCLI_AUTH
exec valkey-cli -e ping
