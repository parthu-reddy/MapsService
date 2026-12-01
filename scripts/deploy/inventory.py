#!/usr/bin/env python3
"""Read-only inventory of a deployment target, written as a JSON receipt and checked against the deployment needs.

  python3 scripts/deploy/inventory.py            # probe, write evidence/deploy/<target>/inventory/<ts>.json, check
  python3 scripts/deploy/inventory.py --check F  # re-check an existing receipt without contacting the host

Exit 0: every requirement holds. Exit 2: probe worked but a requirement fails (the failures are listed).
Exit 1: the target could not be read. Nothing on the host is changed.
"""
import argparse
import datetime
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import remote  # noqa: E402

# One line per fact, "key=value", so the parser never depends on a tool's prose.
PROBE = r'''set -u
kv(){ printf '%s=%s\n' "$1" "$2"; }
. /etc/os-release; kv os_id "$ID"; kv os_version "$VERSION_ID"
kv kernel "$(uname -r)"; kv arch "$(uname -m)"; kv cpus "$(nproc)"
kv mem_kib "$(awk '/MemTotal/{print $2}' /proc/meminfo)"
kv swap_kib "$(awk '/SwapTotal/{print $2}' /proc/meminfo)"
kv root_avail_kib "$(df -Pk / | awk 'NR==2{print $4}')"
kv root_size_kib "$(df -Pk / | awk 'NR==2{print $2}')"
kv block_devices "$(lsblk -dnbo NAME,SIZE,TYPE | awk '$3=="disk"{printf "%s:%s,", $1, $2}')"
for t in docker git make python3 curl; do kv "tool_$t" "$(command -v $t >/dev/null && echo present || echo missing)"; done
kv docker_version "$(docker version --format '{{.Server.Version}}' 2>/dev/null || echo none)"
kv compose_version "$(docker compose version --short 2>/dev/null || echo none)"
kv sudo_noninteractive "$(sudo -n true 2>/dev/null && echo yes || echo no)"
kv listening_tcp "$(ss -Htln | awk '{print $4}' | sed 's/.*://' | sort -un | tr '\n' ',')"
kv input_policy "$(sudo -n iptables -S INPUT 2>/dev/null | tr '\n' ';')"
kv forward_policy "$(sudo -n iptables -S FORWARD 2>/dev/null | tr '\n' ';')"
kv ssh_password_auth "$(sudo -n sshd -T 2>/dev/null | awk '$1=="passwordauthentication"{print $2}')"
kv time_synced "$(timedatectl show -p NTPSynchronized --value 2>/dev/null || echo unknown)"
'''

# The deployment needs, from config/acceptance-deployment-target.json and config/toolchain/stack-images.json
# (the pinned images are linux/arm64). Disk is checked against what this stack needs now, not the 200 GB target.
NEEDS = {
    'arch': lambda f: f['arch'] == 'aarch64',
    'cpus>=4': lambda f: int(f['cpus']) >= 4,
    'mem>=22GiB': lambda f: int(f['mem_kib']) >= 22 * 1024 * 1024,
    'root_avail>=30GiB': lambda f: int(f['root_avail_kib']) >= 30 * 1024 * 1024,
    'sudo_noninteractive': lambda f: f['sudo_noninteractive'] == 'yes',
    'ssh_password_auth_off': lambda f: f['ssh_password_auth'] == 'no',
}
# Reported, not required here: Phase 2 provisions them.
REPORTED = ['docker_version', 'compose_version', 'swap_kib', 'listening_tcp', 'input_policy', 'forward_policy', 'time_synced']


def parse(text):
    facts = {}
    for line in text.splitlines():
        key, sep, value = line.partition('=')
        if sep:
            facts[key] = value
    return facts


def check(facts):
    missing = sorted(set(NEEDS) - {k for k, test in NEEDS.items() if _safe(test, facts)})
    return missing


def _safe(test, facts):
    try:
        return test(facts)
    except (KeyError, ValueError):
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--target', default=remote.DEFAULT_TARGET)
    parser.add_argument('--check', type=Path, help='re-check an existing receipt offline')
    args = parser.parse_args()
    if args.check:
        receipt = json.loads(args.check.read_text())
        facts = receipt['facts']
    else:
        try:
            target = remote.load_target(args.target)
            facts = parse(remote.run(target, PROBE, 'deploy_inventory', 'probe', timeout=60))
        except remote.RemoteError as failure:
            print(f'inventory failed: {failure.kind}', file=sys.stderr)
            return 1
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
        out = remote.ROOT/'evidence/deploy'/args.target/'inventory'/f'{stamp}.json'
        out.parent.mkdir(parents=True, exist_ok=True)
        receipt = dict(schema_version=1, target=args.target, captured_utc=stamp, probe_sha256=hashlib.sha256(PROBE.encode()).hexdigest(),
                       facts=facts, needs=sorted(NEEDS), failed_needs=check(facts))
        out.write_text(json.dumps(receipt, indent=2) + '\n')
        print(out.relative_to(remote.ROOT))
    failed = check(facts)
    for key in REPORTED:
        print(f'{key}: {facts.get(key, "?")}')
    if failed:
        print('failed needs: ' + ', '.join(failed))
        return 2
    print('all needs hold: ' + ', '.join(sorted(NEEDS)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
