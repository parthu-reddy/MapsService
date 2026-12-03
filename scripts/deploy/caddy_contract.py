#!/usr/bin/env python3
"""Prove trusted and untrusted proxy client-IP behavior with an isolated, pinned Caddy fixture.

The fixture proxies run the production Caddyfile's own global options and gateway `reverse_proxy` block, read from
deploy/Caddyfile.cloudflare, with the Cloudflare ranges replaced by the fixture's client address (trusted) or a
documentation range (untrusted). Only the listener and the upstream name differ, so an edit to the production
client-IP directives is what this run tests."""
import base64
import re
import secrets
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pins  # noqa: E402
import remote  # noqa: E402

CADDYFILE = Path(__file__).resolve().parents[2]/'deploy/Caddyfile.cloudflare'


CHECKS = ('trusted_client_ip', 'trusted_ignores_spoofed_xff', 'trusted_xff_alone_ignored', 'untrusted_header_rejected',
          'untrusted_xff_rejected')


def fixture_caddyfile(peer, production=None):
    """The production global options and gateway reverse_proxy block, on plain HTTP :8081 to backend:8080."""
    text = production if production is not None else CADDYFILE.read_text()
    options = re.search(r'^\{\n.*?^\}\n', text, re.S | re.M)
    proxy = re.search(r'^( *)reverse_proxy gateway:8080 \{\n.*?^\1\}\n', text, re.S | re.M)
    if not options or not proxy or '{$MAPS_CLOUDFLARE_RANGES}' not in options.group(0):
        raise ValueError('Caddyfile.cloudflare lacks the global options or the gateway reverse_proxy block')
    return (options.group(0).replace('{$MAPS_CLOUDFLARE_RANGES}', peer) + 'http://:8081 {\n'
            + proxy.group(0).replace('gateway:8080', 'backend:8080') + '}\n')


def script(image):
    tag = secrets.token_hex(8)
    name = f'maps-caddy-contract-{tag}'
    image = shlex.quote(image)
    trusted = base64.b64encode(fixture_caddyfile('TRUSTED_PEER').encode()).decode()
    untrusted = base64.b64encode(fixture_caddyfile('192.0.2.0/24').encode()).decode()
    return f'''set -euo pipefail
n={name}
work=/tmp/$n
cleanup() {{
  docker rm -f $n-trusted $n-untrusted $n-backend $n-client >/dev/null 2>&1 || true
  docker network rm $n >/dev/null 2>&1 || true
  rm -rf "$work"
}}
finish() {{  # finish [code]: a signal passes its own non-zero code; EXIT keeps the script's status
  rc=$?
  [ -z "${{1:-}}" ] || rc=$1
  trap - EXIT HUP INT TERM
  if [ "$rc" -ne 0 ]; then
    echo fixture_exit=$rc
    for role in backend trusted untrusted client; do
      printf '%s=' "$role"
      docker inspect --format '{{{{.State.Status}}}} {{{{.State.ExitCode}}}}' $n-$role 2>/dev/null || echo absent
      docker logs --tail 8 $n-$role 2>&1 || true
    done
  fi
  cleanup
  exit $rc
}}
trap finish EXIT
trap 'finish 129' HUP
trap 'finish 130' INT
trap 'finish 143' TERM
install -d -m 0700 "$work"
cat > "$work/backend.Caddyfile" <<'EOF'
{{
 auto_https off
}}
http://:8080 {{
 respond "{{http.request.header.X-Forwarded-For}}"
}}
EOF
printf '%s' '{trusted}' | base64 -d > "$work/trusted.Caddyfile"
printf '%s' '{untrusted}' | base64 -d > "$work/untrusted.Caddyfile"
docker network create --internal $n >/dev/null
docker run -d --name $n-client --network $n --pull never --entrypoint sh {image} -c 'while :; do sleep 10; done' >/dev/null
ip=$(docker inspect --format '{{{{range .NetworkSettings.Networks}}}}{{{{.IPAddress}}}}{{{{end}}}}' $n-client)
sed -i "s|TRUSTED_PEER|$ip/32|" "$work/trusted.Caddyfile"
docker run -d --name $n-backend --network $n --network-alias backend --pull never -v $work/backend.Caddyfile:/etc/caddy/Caddyfile:ro {image} >/dev/null
docker run -d --name $n-trusted --network $n --network-alias trusted --pull never -v $work/trusted.Caddyfile:/etc/caddy/Caddyfile:ro {image} >/dev/null
docker run -d --name $n-untrusted --network $n --network-alias untrusted --pull never -v $work/untrusted.Caddyfile:/etc/caddy/Caddyfile:ro {image} >/dev/null
ready=0
for attempt in 1 2 3 4 5 6 7 8 9 10; do
  docker exec $n-client wget -q -T 2 -O /dev/null http://trusted:8081 && ready=1 && break
  sleep 1
done
[ "$ready" = 1 ] || {{ echo trusted_ready=failed; docker exec $n-client wget -S -T 3 -O /dev/null http://trusted:8081; exit 1; }}
fetch() {{ # fetch <proxy> <header>...: the X-Forwarded-For the backend received
  proxy=$1; shift
  args=""
  for header in "$@"; do args="$args --header=$header"; done
  docker exec $n-client wget -q -T 3 -O - $args http://$proxy:8081 || {{ echo "fetch_failed=$proxy"; exit 1; }}
}}
check() {{ # check <name> <got> <want>
  [ "$2" = "$3" ] && echo "$1=ok" || {{ printf '%s=failed body=%s expected=%s\n' "$1" "$2" "$3"; exit 1; }}
}}
check trusted_client_ip "$(fetch trusted CF-Connecting-IP:198.51.100.23)" 198.51.100.23
check trusted_ignores_spoofed_xff "$(fetch trusted CF-Connecting-IP:198.51.100.23 X-Forwarded-For:203.0.113.9)" 198.51.100.23
check trusted_xff_alone_ignored "$(fetch trusted X-Forwarded-For:203.0.113.9)" "$ip"
check untrusted_header_rejected "$(fetch untrusted CF-Connecting-IP:198.51.100.23)" "$ip"
check untrusted_xff_rejected "$(fetch untrusted CF-Connecting-IP:198.51.100.23 X-Forwarded-For:203.0.113.9)" "$ip"
'''


def main():
    found, failures = pins.load()
    if failures:
        print(f'pins: {"; ".join(failures)}', file=sys.stderr)
        return 1
    try:
        output = remote.run(remote.load_target(), script(pins.reference('caddy', found['caddy'])),
                            'caddy_contract', 'isolated_proxy_fixture', timeout=120, root=True)
    except remote.RemoteError as failure:
        print(f'caddy_contract failed: {failure.kind}', file=sys.stderr)
        return 1
    print(output, end='')
    if any(f'{name}=ok' not in output.splitlines() for name in CHECKS):
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
