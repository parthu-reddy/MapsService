#!/usr/bin/env python3
"""Prove trusted and untrusted proxy client-IP behavior with an isolated, pinned Caddy fixture."""
import secrets
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pins  # noqa: E402
import remote  # noqa: E402


def script(image):
    tag = secrets.token_hex(8)
    name = f'maps-caddy-contract-{tag}'
    image = shlex.quote(image)
    return f'''set -euo pipefail
n={name}
work=/tmp/$n
cleanup() {{
  docker rm -f $n-trusted $n-untrusted $n-backend $n-client >/dev/null 2>&1 || true
  docker network rm $n >/dev/null 2>&1 || true
  rm -rf "$work"
}}
finish() {{
  rc=$?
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
  exit 0
}}
trap finish EXIT HUP INT TERM
install -d -m 0700 "$work"
cat > "$work/backend.Caddyfile" <<'EOF'
{{
 auto_https off
}}
http://:8080 {{
 respond "{{http.request.header.X-Forwarded-For}}"
}}
EOF
cat > "$work/trusted.Caddyfile" <<'EOF'
{{
 auto_https off
 servers {{
  trusted_proxies static TRUSTED_PEER
  client_ip_headers CF-Connecting-IP
  trusted_proxies_strict
 }}
}}
http://:8081 {{
 reverse_proxy backend:8080 {{
  header_up X-Forwarded-For {{client_ip}}
 }}
}}
EOF
sed 's/TRUSTED_PEER/192.0.2.0\\/24/' "$work/trusted.Caddyfile" > "$work/untrusted.Caddyfile"
docker network create --internal $n >/dev/null
docker run -d --name $n-client --network $n --pull never --entrypoint sh {image} -c 'while :; do sleep 10; done' >/dev/null
ip=$(docker inspect --format '{{{{range .NetworkSettings.Networks}}}}{{{{.IPAddress}}}}{{{{end}}}}' $n-client)
sed -i "s/TRUSTED_PEER/$ip\\/32/" "$work/trusted.Caddyfile"
docker run -d --name $n-backend --network $n --network-alias backend --pull never -v $work/backend.Caddyfile:/etc/caddy/Caddyfile:ro {image} >/dev/null
docker run -d --name $n-trusted --network $n --network-alias trusted --pull never -v $work/trusted.Caddyfile:/etc/caddy/Caddyfile:ro {image} >/dev/null
docker run -d --name $n-untrusted --network $n --network-alias untrusted --pull never -v $work/untrusted.Caddyfile:/etc/caddy/Caddyfile:ro {image} >/dev/null
ready=0
for attempt in 1 2 3 4 5 6 7 8 9 10; do
  docker exec $n-client wget -q -T 2 -O /dev/null http://trusted:8081 && ready=1 && break
  sleep 1
done
[ "$ready" = 1 ] || {{ echo trusted_ready=failed; docker exec $n-client wget -S -T 3 -O /dev/null http://trusted:8081; exit 1; }}
if ! trusted=$(docker exec $n-client wget -q -T 3 -O - --header='CF-Connecting-IP: 198.51.100.23' http://trusted:8081); then
  echo trusted_fetch=failed; exit 1
fi
if ! untrusted=$(docker exec $n-client wget -q -T 3 -O - --header='CF-Connecting-IP: 198.51.100.23' http://untrusted:8081); then
  echo untrusted_fetch=failed; exit 1
fi
[ "$trusted" = 198.51.100.23 ] || {{ printf 'trusted_client_ip=failed body=%s\n' "$trusted"; exit 1; }}
[ "$untrusted" = "$ip" ] || {{ printf 'untrusted_header_rejected=failed body=%s expected=%s\n' "$untrusted" "$ip"; exit 1; }}
echo trusted_client_ip=ok
echo untrusted_header_rejected=ok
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
    if 'trusted_client_ip=ok' not in output or 'untrusted_header_rejected=ok' not in output:
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
