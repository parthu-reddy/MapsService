#!/usr/bin/env python3
"""Signed-in areas on staging are on and wired as intended (P14-T005 Phase 1). Run by `stack.py verify`; also on its own:

    python3 scripts/deploy/private_features_check.py                 # the checks below, receipt in evidence/
    python3 scripts/deploy/private_features_check.py --martin-probe  # before shipping the Martin TLS change

Checks (each a named boolean; a failed remote call is a named False, never a crash):
- areas_config: the edge runs with MAPS_PRIVATE_AREAS_CONFIG=/run/maps/areas-config.json, and that file (65532, 0400)
  names config/deploy/area-coverage.json's release and source kind, with /run/maps/areas-dsn as its database file;
- areas_dsn: that DSN file (65532, 0400) logs in as areas_runtime with sslmode=verify-full;
- coverage_release: the database has the manifest's release, of its source kind, with its cell count and ordered cell
  hashes (what area_coverage.py loaded);
- areas_closed_to_anonymous: GET /api/v1/areas without credentials answers 401 JSON through the public hostname, not
  404 (feature off) and not the SPA fallback (CP-105);
- no_startup_refusal: the running edge's log has no private_area_startup_refused;
- martin_tls: the running Martin's DSN asks for sslmode=verify-full and Martin is healthy.

The VM side prints only `check <name> <yes|no>` lines. Everything printed or kept passes redact(), which removes the
password of any DSN and the value of any *PASSWORD/*SECRET assignment: on 14 Dec 2026 an ad-hoc probe printed a DSN
password into a transcript.
"""
import argparse
import datetime
import http.client
import json
import re
import secrets
import ssl
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import pins  # noqa: E402
import remote  # noqa: E402

CHECKS = ('areas_config', 'areas_dsn', 'coverage_release', 'areas_closed_to_anonymous', 'no_startup_refusal', 'martin_tls')
EVIDENCE = ROOT/'evidence/deploy/private-features'
DSN_PASSWORD = re.compile(r'(postgres(?:ql)?://[^:/@\s]*:)[^@\s]*@', re.IGNORECASE)
ASSIGNED_SECRET = re.compile(r'((?:PASSWORD|SECRET|PASSWD|TOKEN|KEY)[A-Z_]*\s*[=:]\s*)\S+', re.IGNORECASE)
KEYWORD_PASSWORD = re.compile(r'(\bpassword\s*=\s*)(?:\'[^\']*\'|\S+)', re.IGNORECASE)


def redact(text):
    """text with every DSN password and assigned secret value replaced by [REDACTED]."""
    text = DSN_PASSWORD.sub(r'\1[REDACTED]@', text)
    text = KEYWORD_PASSWORD.sub(r'\1[REDACTED]', text)
    return ASSIGNED_SECRET.sub(r'\1[REDACTED]', text)


VM_SCRIPT = r"""set -u
C="__COMPOSE__"
say() { if [ "$2" = 0 ]; then echo "check $1 yes"; else echo "check $1 no"; fi; }
# The edge image has no shell tools: read the volume the edge mounts at /run/maps through the pinned database image.
edge_file() { docker run --rm --network none -v __PROJECT___edge_secrets:/e:ro --entrypoint sh '__READER_IMAGE__' -c "$2 /e/$1" 2>/dev/null; }
edge=$($C ps -q edge 2>/dev/null | head -n1)
martin=$($C ps -q martin 2>/dev/null | head -n1)
# areas_config: the edge's environment and the placed file, compared field by field with the manifest's values.
rc=1
if [ -n "$edge" ] && docker inspect --format '{{range .Config.Env}}{{println .}}{{end}}' "$edge" | grep -qx 'MAPS_PRIVATE_AREAS_CONFIG=/run/maps/areas-config.json'; then
  cfg=$(edge_file areas-config.json cat) || cfg=''
  meta=$(edge_file areas-config.json 'stat -c %u:%a') || meta=''
  want='{"version":1,"mode":"__KIND__","database_file":"/run/maps/areas-dsn","coverage_release":"__RELEASE__"}'
  [ "$cfg" = "$want" ] && [ "$meta" = 65532:400 ] && rc=0
fi
say areas_config $rc
# areas_dsn: the login name and TLS mode only; the password never leaves this shell.
rc=1
if [ -n "$edge" ]; then
  dsn=$(edge_file areas-dsn cat) || dsn=''
  meta=$(edge_file areas-dsn 'stat -c %u:%a') || meta=''
  case "$dsn" in postgres://areas_runtime:*@database:5432/maps\?sslmode=verify-full\&sslrootcert=/run/maps/database-ca.pem) [ "$meta" = 65532:400 ] && rc=0 ;; esac
  unset dsn
fi
say areas_dsn $rc
# coverage_release: the loaded release against the manifest (the same SQL as area_coverage.py check).
rc=1
got=$($C exec -T database psql -X -q -At -U maps_bootstrap -d maps 2>/dev/null <<'SQL'
SELECT coalesce(max(source_kind),'none')||' '||(SELECT count(*) FROM spatial.postal_coverage WHERE release_id='__RELEASE__' AND purpose='product_supported')||' '||(SELECT encode(sha256(convert_to(coalesce(string_agg(region_id||' '||encode(sha256(public.ST_AsEWKB(canonical,'NDR')),'hex')||E'\n','' ORDER BY region_id),''),'UTF8')),'hex') FROM spatial.postal_coverage WHERE release_id='__RELEASE__') FROM spatial.postal_releases WHERE id='__RELEASE__';
SQL
) || got=''
[ "$got" = '__KIND__ __CELLS__ __CELLS_LIST__' ] && rc=0
say coverage_release $rc
# no_startup_refusal: the running edge's whole log since it started.
rc=1
if [ -n "$edge" ]; then
  logs=$(docker logs "$edge" 2>&1) && { printf '%s' "$logs" | grep -q private_area_startup_refused || rc=0; }
fi
say no_startup_refusal $rc
# martin_tls: the DSN's mode only, and Martin's health.
rc=1
if [ -n "$martin" ]; then
  mode=$(docker inspect --format '{{range .Config.Env}}{{println .}}{{end}}' "$martin" | sed -n 's/^MAPS_MARTIN_DSN=.*[?&]sslmode=\([a-z-]*\).*$/\1/p')
  health=$(docker inspect --format '{{.State.Health.Status}}' "$martin")
  [ "$mode" = verify-full ] && [ "$health" = healthy ] && rc=0
fi
say martin_tls $rc
"""

# Runs a throwaway Martin from the pinned image on the stack's data network with the national config's TLS settings
# and only the Postgres source. `database` (the certificate's name) must start healthy; the database container's own
# name (not on the certificate) must be refused. The DSN goes through a 0600 env file, never argv.
MARTIN_PROBE = r"""set -u
C="__COMPOSE__"; image='__MARTIN_IMAGE__'; net='__PROJECT___data'; run="martin-tls-probe-$$"
work=$(mktemp -d); trap 'docker rm -f "$run-right" "$run-wrong" >/dev/null 2>&1; rm -rf "$work"' EXIT
db=$(docker inspect --format '{{.Name}}' "$($C ps -q database | head -n1)" | tr -d /)
install -m 0444 __RUNTIME__/private/database-ca.pem "$work/database-ca.pem"
cat > "$work/martin.yaml" <<'YAML'
listen_addresses: '0.0.0.0:3000'
web_ui: disable
postgres:
  connection_string: ${MAPS_MARTIN_DSN}
  ssl_root_cert: /run/martin/database-ca.pem
  pool_size: 1
  auto_publish: false
  functions:
    public_fixture:
      schema: tiles_public
      function: public_fixture
YAML
chmod 0644 "$work/martin.yaml"
for case in right wrong; do
  host=database; [ "$case" = wrong ] && host="$db"
  umask 077
  printf 'MAPS_MARTIN_DSN=postgres://martin_runtime:%s@%s:5432/maps?sslmode=verify-full\n' "$(cat __RUNTIME__/private/martin_password)" "$host" > "$work/$case.env"
  docker run -d --name "$run-$case" --network "$net" --user 65532:65532 --read-only --cap-drop ALL --memory 128m \
    --env-file "$work/$case.env" -v "$work/martin.yaml:/martin.yaml:ro" -v "$work/database-ca.pem:/run/martin/database-ca.pem:ro" \
    "$image" --config /martin.yaml >/dev/null || { echo "probe $case start_failed"; continue; }
  rm -f "$work/$case.env"
  # Martin's image has no shell, so its own health command cannot run under --health-cmd: ask from a sidecar on the
  # same network. Serving the function's TileJSON needs the Postgres source, which needs the verified connection.
  state=unknown
  for i in $(seq 1 30); do
    running=$(docker inspect --format '{{.State.Status}}' "$run-$case" 2>/dev/null)
    [ "$running" = running ] || { state="$running"; break; }
    if docker run --rm --network "$net" --entrypoint wget '__READER_IMAGE__' -q -T 3 -O /dev/null "http://$run-$case:3000/public_fixture" 2>/dev/null; then
      state=serving; break
    fi
    state=not_serving
    sleep 1
  done
  echo "probe $case $state"
  docker logs --tail 8 "$run-$case" 2>&1 | sed "s/^/log $case /"
  echo "probe $case $state"
done
"""


def vm_script(manifest, compose, project, reader_image):
    return (VM_SCRIPT.replace('__COMPOSE__', compose).replace('__PROJECT__', project).replace('__READER_IMAGE__', reader_image)
            .replace('__RELEASE__', manifest['release_id']).replace('__KIND__', manifest['source_kind'])
            .replace('__CELLS__', str(manifest['cells'])).replace('__CELLS_LIST__', manifest['cells_list_sha256']))


def parse_checks(text):
    """`check <name> <yes|no>` lines -> {name: bool} for the VM-side checks; anything else is ignored."""
    found = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[0] == 'check' and parts[2] in ('yes', 'no'):
            found[parts[1]] = parts[2] == 'yes'
    return found


def anonymous_status(host, fetch=None):
    """(status, content type, body head) of an anonymous GET /api/v1/areas through the public hostname."""
    if fetch:
        return fetch('/api/v1/areas')
    connection = http.client.HTTPSConnection(host, 443, context=ssl.create_default_context(), timeout=20)
    try:
        connection.request('GET', '/api/v1/areas', headers={'Accept': 'application/json'})
        response = connection.getresponse()
        return response.status, response.headers.get('Content-Type') or '', response.read(4096)
    finally:
        connection.close()


def anonymous_closed(status, content_type, body):
    """401 with a JSON problem body: the feature is mounted and guarded. 404 means it is off; HTML is the SPA."""
    return status == 401 and 'json' in content_type and not body.lstrip().startswith(b'<')


def run_checks(config, target, manifest, fetch=None):
    """{check: bool} for CHECKS, plus detail with only redacted text."""
    import stack
    found, failures = pins.load()
    reader = pins.reference('postgis', found['postgis']) if not failures else 'postgis-unpinned'
    started = time.monotonic()
    try:
        text = remote.run(target, vm_script(manifest, stack.COMPOSE, stack.PROJECT, reader), 'private_features', 'vm_checks',
                          timeout=300, root=True, retain_stderr=False)
    except remote.RemoteError as failure:
        remote.log('private_features', 'vm_checks', secrets.token_hex(8), started, failure.kind)
        text = ''
    results = dict.fromkeys(CHECKS, False)
    results.update({name: ok for name, ok in parse_checks(text).items() if name in results})
    detail = dict(vm_lines=redact(text).splitlines()[:40])
    try:
        status, content_type, body = anonymous_status(config['public_hostname'], fetch)
        results['areas_closed_to_anonymous'] = anonymous_closed(status, content_type, body)
        detail['anonymous'] = dict(status=status, content_type=redact(content_type), body=redact(body[:300].decode(errors='replace')))
    except (OSError, http.client.HTTPException) as failure:
        detail['anonymous'] = dict(error=type(failure).__name__)
    return results, detail


def martin_probe(target):
    """{'right': state, 'wrong': state} from MARTIN_PROBE; passes only when the right name serves the Postgres source
    and the wrong name never does."""
    import stack
    found, failures = pins.load()
    if failures:
        raise SystemExit('; '.join(failures))
    script = (MARTIN_PROBE.replace('__COMPOSE__', stack.COMPOSE).replace('__PROJECT__', stack.PROJECT)
              .replace('__RUNTIME__', stack.SERVER_RUNTIME).replace('__MARTIN_IMAGE__', pins.reference('martin', found['martin']))
              .replace('__READER_IMAGE__', pins.reference('postgis', found['postgis'])))
    text = remote.run(target, script, 'private_features', 'martin_probe', timeout=300, root=True, retain_stderr=False)
    states = {parts[1]: parts[2] for parts in (line.split() for line in text.splitlines()) if len(parts) == 3 and parts[0] == 'probe'}
    ok = states.get('right') == 'serving' and states.get('wrong') in ('not_serving', 'exited', 'dead')
    return ok, states, redact(text)


def receipt(kind, payload):
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    path = EVIDENCE/f"{datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{kind}.json"
    path.write_text(redact(json.dumps(payload, indent=2)) + '\n')
    return path.relative_to(ROOT)


def main(argv=None):
    import stack
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--martin-probe', action='store_true')
    args = parser.parse_args(argv)
    target = remote.load_target()
    if args.martin_probe:
        ok, states, text = martin_probe(target)
        path = receipt('martin-probe', dict(ok=ok, states=states, output=text))
        print(redact(json.dumps(dict(ok=ok, states=states, receipt=str(path)), indent=2)))
        return 0 if ok else 1
    results, detail = run_checks(stack.load_config(), target, stack.area_coverage())
    path = receipt('check', dict(results=results, detail=detail))
    print(redact(json.dumps(dict(results=results, receipt=str(path)), indent=2)))
    return 0 if all(results.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
