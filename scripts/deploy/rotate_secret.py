#!/usr/bin/env python3
"""Rotate one runtime-login password in OCI Vault, then prove staging runs the new value.

  python3 scripts/deploy/rotate_secret.py rotate maps-martin-password
  python3 scripts/deploy/stack.py deploy          # fetches the new version, ALTER ROLE, recreates the service
  python3 scripts/deploy/rotate_secret.py check maps-martin-password

rotate generates the new value on the VM (never on the laptop) and writes it as the CURRENT version of the existing
secret through instance-principal authentication. check compares the runtime copy the deploy fetched with the CURRENT
Vault version. Both print only version numbers and yes/no, never a value or a digest of one.
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import remote  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
# Only the 64-hex runtime login passwords, which stack.py re-applies with ALTER ROLE on every up. The database
# bootstrap password, keys and store passwords have their own lifecycles and are refused here.
ROTATABLE = {
    'maps-martin-password': 'martin_password',
    'maps-relay-password': 'relay_password',
    'maps-areas-password': 'areas_password',
}
PRIVATE = '/opt/maps/runtime/private'

LOOKUP = '''set -euo pipefail
export OCI_CLI_SUPPRESS_FILE_PERMISSIONS_WARNING=True
id=$(oci vault secret list --compartment-id {compartment} --vault-id {vault} --name {name} --lifecycle-state ACTIVE \
  --all --auth instance_principal --query 'data[0].id' --raw-output)
case "$id" in ocid1.vaultsecret.*) ;; *) echo "failed: secret_missing"; exit 0 ;; esac
version() {{ oci secrets secret-bundle get --secret-id "$id" --auth instance_principal \
  --query 'data."version-number"' --raw-output; }}
'''

ROTATE = LOOKUP + '''before=$(version)
value=$(openssl rand -hex 32 | base64 -w0)
oci vault secret update-base64 --secret-id "$id" --secret-content-content "$value" --secret-content-stage CURRENT \
  --auth instance_principal --query 'data.id' --raw-output >/dev/null
unset value
after=$before
for attempt in $(seq 1 30); do
  after=$(version)
  [ "$after" != "$before" ] && break
  sleep 2
done
echo "version_before $before"
echo "version_after $after"
'''

CHECK = LOOKUP + '''current=$(oci secrets secret-bundle get --secret-id "$id" --auth instance_principal \
  --query 'data."secret-bundle-content".content' --raw-output | base64 -d | sha256sum | cut -d' ' -f1)
runtime=$(sha256sum {private}/{file} | cut -d' ' -f1)
echo "version_current $(version)"
[ "$current" = "$runtime" ] && echo "runtime_matches_vault yes" || echo "runtime_matches_vault no"
'''


def script(kind, name, target):
    if name not in ROTATABLE:
        raise SystemExit(f'not_rotatable: {name}')
    ids = {key: target.get(key) for key in ('maps_vault_ocid', 'maps_compartment_ocid')}
    if not all(ids.values()):
        raise SystemExit('vault_identifiers_missing')
    template = ROTATE if kind == 'rotate' else CHECK
    return template.format(compartment=ids['maps_compartment_ocid'], vault=ids['maps_vault_ocid'], name=name,
                           private=PRIVATE, file=ROTATABLE[name])


def parse(text):
    values = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[0] in ('version_before', 'version_after', 'version_current',
                                            'runtime_matches_vault'):
            values[parts[0]] = parts[1]
        elif line.startswith('failed:'):
            values['failed'] = line.split(':', 1)[1].strip()
    return values


def verdict(kind, values):
    if 'failed' in values:
        return False
    if kind == 'rotate':
        before, after = values.get('version_before', ''), values.get('version_after', '')
        return before.isdigit() and after.isdigit() and int(after) > int(before)
    return values.get('runtime_matches_vault') == 'yes'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('action', choices=['rotate', 'check'])
    parser.add_argument('name', choices=sorted(ROTATABLE))
    args = parser.parse_args(argv)
    target = remote.load_target()
    text = remote.run(target, script(args.action, args.name, target), 'rotate_secret', args.action, timeout=180,
                      root=True, retain_stderr=False)
    values = parse(text)
    ok = verdict(args.action, values)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    out = ROOT/'evidence/deploy/oracle-staging/rotation'
    out.mkdir(parents=True, exist_ok=True)
    path = out/f'{stamp}-{args.action}-{args.name}.json'
    path.write_text(json.dumps(dict(action=args.action, name=args.name, passed=ok, values=values), indent=2) + '\n')
    print(json.dumps(dict(passed=ok, values=values, receipt=str(path.relative_to(ROOT)))))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
