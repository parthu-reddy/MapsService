#!/usr/bin/env python3
"""Run the native area suites (TestNativeAreas, then TestNativeAreaGeometry) on the Oracle VM against a throwaway
container of the pinned PostGIS image (deploy/pins/postgis.env).

    python3 scripts/areageometry/native_oracle.py [--run REGEX]

Only the VM can pull the pinned image (the laptop's registry login is refused, 14 Dec 2026), and native suites are not
part of CI. The test binary is built here for linux/arm64 and sent to a private scratch folder on the VM. The database
and the test client run on an internal Docker network with CPU and memory caps; the database password is generated on
the VM and never leaves it. Everything the run created (containers, network, scratch folder) is removed on exit,
success or failure. Evidence: evidence/P08/geometry-oracle/<run>/ (output, required-case verdict, input hashes).
Exit 0 only when both suites pass with every required subtest of probe.py's SCHEMA_CASES and GEOMETRY_CASES.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'scripts/deploy'), str(ROOT/'scripts/areageometry')]
import pins  # noqa: E402
import probe  # noqa: E402
import remote  # noqa: E402

GO = ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go'
SCRATCH = '/opt/maps/scratch'
LABEL = 'mapsservice.area-native'

VM_SCRIPT = r"""set -u
rid='__RID__'; work='__WORK__'; image='__IMAGE__'; tests='__TESTS__'
net="area-native-$rid"; db="area-native-db-$rid"; client="area-native-client-$rid"
cleanup() {
  docker rm -f "$db" "$client" >/dev/null 2>&1
  docker network rm "$net" >/dev/null 2>&1
  rm -rf "$work"
}
trap cleanup EXIT
chmod 0755 "$work" "$work/areas.test" "$work/fixtures"
install -d -m 0755 "$work/secrets"
password=$(openssl rand -hex 32)
for name in operator spatial routing martin; do
  user=fixture_$name; [ "$name" = operator ] && user=maps_bootstrap
  [ "$name" = operator ] && secret=$password || secret=$(openssl rand -hex 32)
  printf 'postgres://%s:%s@database:5432/maps?sslmode=disable\n' "$user" "$secret" > "$work/secrets/${name}_dsn"
done
chmod 0444 "$work"/secrets/*
docker network create --internal --label "$LABEL_KV" "$net" >/dev/null || { echo "native=network_failed"; exit 0; }
docker run -d --name "$db" --label "$LABEL_KV" --network "$net" --network-alias database --cpus 1 --memory 1g \
  -e POSTGRES_DB=maps -e POSTGRES_USER=maps_bootstrap -e POSTGRES_PASSWORD="$password" "$image" >/dev/null \
  || { echo "native=database_failed"; exit 0; }
unset password
ready=no
for i in $(seq 1 90); do
  docker exec "$db" pg_isready -h 127.0.0.1 -U maps_bootstrap -d maps >/dev/null 2>&1 && { ready=yes; break; }
  sleep 1
done
[ "$ready" = yes ] || { echo "native=database_not_ready"; exit 0; }
rc=0
for name in $tests; do
  docker run --rm --name "$client" --label "$LABEL_KV" --network "$net" --read-only --cap-drop ALL \
    --security-opt no-new-privileges:true --user 65532:65532 --cpus 1 --memory 256m --pids-limit 96 \
    -e MAPS_DATABASE_FIXTURE=owned-disposable \
    -v "$work/areas.test:/areas.test:ro" -v "$work/secrets:/secrets:ro" -v "$work/fixtures:/fixtures:ro" \
    --entrypoint /areas.test "$image" -test.v -test.count 1 -test.run "^$name\$" -test.timeout 600s 2>&1 || rc=$?
  [ "$rc" = 0 ] || break
done
echo "native=exit_$rc"
""".replace('$LABEL_KV', f'{LABEL}=$rid')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def required_cases(output, suites):
    """{suite/case: passed} for every required subtest of the suites that ran."""
    wanted = {'TestNativeAreas': probe.SCHEMA_CASES, 'TestNativeAreaGeometry': probe.GEOMETRY_CASES}
    return {f'{suite}/{case}': f'--- PASS: {suite}/{case} (' in output for suite in suites for case in wanted[suite]}


def redact(text, secrets_seen=()):
    """Remove anything that looks like a DSN password, and any known secret, from text kept as evidence."""
    text = re.sub(r'(postgres(?:ql)?://[^:/@\s]+:)[^@\s]+@', r'\1[REDACTED]@', text)
    for value in secrets_seen:
        text = text.replace(value, '[REDACTED]')
    return text


def build(out):
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off', GOPATH=str(ROOT/'.tools/go-path'),
               GOCACHE=str(ROOT/'.tools/go-cache'), CGO_ENABLED='0', GOOS='linux', GOARCH='arm64', GOFLAGS='-mod=readonly')
    subprocess.run([str(GO), 'test', '-tags', 'integration', '-c', '-o', str(out), './internal/areas'], cwd=ROOT, env=env,
                   check=True, timeout=300)
    return out.read_bytes()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--suites', default='TestNativeAreas,TestNativeAreaGeometry',
                        help='comma-separated suites, run in this order (TestNativeAreas provisions the fixture logins)')
    args = parser.parse_args(argv)
    suites = [s for s in args.suites.split(',') if s]
    if not suites or any(s not in ('TestNativeAreas', 'TestNativeAreaGeometry') for s in suites):
        parser.error('unknown suite')
    rid = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + secrets.token_hex(3)
    evidence = ROOT/'evidence/P08/geometry-oracle'/rid
    evidence.mkdir(parents=True)
    found, failures = pins.load()
    if failures:
        raise SystemExit('; '.join(failures))
    image = pins.reference('postgis', found['postgis'])
    fixture = (ROOT/'tests/fixtures/areas/geometry.json').read_bytes()
    with tempfile.TemporaryDirectory() as scratch:
        binary = build(Path(scratch)/'areas.test')
    target = remote.load_target()
    work = f'{SCRATCH}/area-native-{rid}'
    remote.send_bytes(target, f'{work}/areas.test', binary, mode='0755')
    remote.send_bytes(target, f'{work}/fixtures/geometry.json', fixture, mode='0644')
    script = (VM_SCRIPT.replace('__RID__', rid).replace('__WORK__', work).replace('__IMAGE__', image)
              .replace('__TESTS__', ' '.join(suites)))
    try:
        output = remote.run(target, script, 'area_native_oracle', 'suites', timeout=1500, root=True)
    except remote.RemoteError as failure:
        output = f'native=remote_{failure.kind}\n'
    output = redact(output)
    (evidence/'output.txt').write_text(output)
    cases = required_cases(output, suites)
    passed = 'native=exit_0' in output.splitlines() and all(cases.values())
    report = dict(run=rid, image=image, suites=suites, test_binary_sha256=sha(binary), fixture_sha256=sha(fixture),
                  cases=cases, outcome='passed' if passed else 'failed',
                  failed_cases=sorted(k for k, v in cases.items() if not v))
    (evidence/'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(evidence=str(evidence.relative_to(ROOT)), outcome=report['outcome'],
                          failed_cases=report['failed_cases']), indent=2))
    return 0 if passed else 1


if __name__ == '__main__':
    sys.exit(main())
