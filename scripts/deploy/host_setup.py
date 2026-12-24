#!/usr/bin/env python3
"""Idempotent host baseline for a deployment target (docs/deployment/OracleStagingDeployment/Phase2_HostBaseline).

  python3 scripts/deploy/host_setup.py                # converge the host, then run every check; writes a receipt
  python3 scripts/deploy/host_setup.py --check        # read-only: every named assertion against the live host
  python3 scripts/deploy/host_setup.py --reboot-check # reboot, wait for SSH, then --check

Exit 0: every assertion holds. Exit 2: an assertion failed (named). Exit 1: the host could not be reached or changed.
Each converge step compares the current state first, so a second run reports `changed: []`.
"""
import argparse
import base64
import datetime
import hashlib
import json
import secrets
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import remote  # noqa: E402
import cloudflare_ranges  # noqa: E402

CONFIG = remote.ROOT/'config/deploy/oracle-staging.json'
DOCKER_LIST = '/etc/apt/sources.list.d/docker.list'
KEYRING = '/etc/apt/keyrings/docker.asc'
RULES_V4 = '/etc/iptables/rules.v4'
SWAPFILE = '/swapfile'
CONTAINERD_CONFIG = '/etc/containerd/config.toml'
DATA_UNITS = '/etc/systemd/system/{}.service.d/90-maps-data.conf'
SWAP_SYSCTL = '/etc/sysctl.d/90-maps-swap.conf'
JOURNALD = '/etc/systemd/journald.conf.d/90-maps.conf'
# No crash report or memory image is kept: it can hold private data (docs/development/TELEMETRY-RETENTION-POLICY-DRAFT.md, section 2).
# Stopping Ubuntu's reporter (apport) alone would leave the pattern `core`, and a crash would then write a file where the program runs.
CRASH_SYSCTL, CRASH_PATTERN, APPORT = '/etc/sysctl.d/99-maps-no-crash-dumps.conf', '|/bin/false', '/etc/default/apport'
# Oracle's image rules (kept byte-for-byte except the trailing FORWARD REJECT, which breaks Docker after a reload).
ORACLE_COMMENT = ('See the Oracle-Provided Images section in the Oracle Cloud Infrastructure documentation for security '
                  'impact of modifying or removing this rule')
INSTANCE_SERVICES = [
    '-d 169.254.0.2/32 -p tcp -m owner --uid-owner 0 -m tcp --dport 3260',
    '-d 169.254.2.0/24 -p tcp -m owner --uid-owner 0 -m tcp --dport 3260',
    '-d 169.254.4.0/24 -p tcp -m owner --uid-owner 0 -m tcp --dport 3260',
    '-d 169.254.5.0/24 -p tcp -m owner --uid-owner 0 -m tcp --dport 3260',
    '-d 169.254.0.2/32 -p tcp -m tcp --dport 80',
    '-d 169.254.169.254/32 -p udp -m udp --dport 53',
    '-d 169.254.169.254/32 -p tcp -m tcp --dport 53',
    '-d 169.254.0.3/32 -p tcp -m owner --uid-owner 0 -m tcp --dport 80',
    '-d 169.254.0.4/32 -p tcp -m tcp --dport 80',
    '-d 169.254.169.254/32 -p tcp -m tcp --dport 80',
    '-d 169.254.169.254/32 -p udp -m udp --dport 67',
    '-d 169.254.169.254/32 -p udp -m udp --dport 69',
    '-d 169.254.169.254/32 -p udp --dport 123',
]
INSTANCE_SERVICES_REJECT = ['-d 169.254.0.0/16 -p tcp -m tcp', '-j REJECT --reject-with tcp-reset',
                            '-d 169.254.0.0/16 -p udp -m udp', '-j REJECT --reject-with icmp-port-unreachable']
# INPUT is the same in both access modes: published container ports are DNATed and traverse FORWARD (DOCKER-USER),
# never INPUT, because the userland proxy is off.
INPUT_RULES = [
    '-A INPUT -m state --state RELATED,ESTABLISHED -j ACCEPT',
    '-A INPUT -p icmp -j ACCEPT',
    '-A INPUT -i lo -j ACCEPT',
    '-A INPUT -p tcp -m state --state NEW -m tcp --dport 22 -j ACCEPT',
    '-A INPUT -j REJECT --reject-with icmp-host-prohibited',
]


def load_config():
    return json.loads(CONFIG.read_text())


def docker_user_rules(config, allowed_cidrs):
    """DOCKER-USER, in `iptables -S` form. Replies and anything not arriving on the external interface pass; new
    inbound traffic reaches a published port only from an allowed source (Cloudflare's pinned ranges) on an https port."""
    interface = config['external_interface']
    if not allowed_cidrs:
        raise ValueError('allowed_cidrs required: the pinned Cloudflare ranges')
    ports = ','.join(str(p) for p in config['https_ports'])
    return ['-A DOCKER-USER -m conntrack --ctstate RELATED,ESTABLISHED -j RETURN',
            f'-A DOCKER-USER ! -i {interface} -j RETURN',
            *(f'-A DOCKER-USER -s {cidr} -i {interface} -p tcp -m multiport --dports {ports} -j RETURN' for cidr in allowed_cidrs),
            f'-A DOCKER-USER -i {interface} -j DROP']


def rules_v4(config, allowed_cidrs):
    lines = ['# Written by scripts/deploy/host_setup.py from config/deploy/oracle-staging.json.',
             "# Oracle's image rules are kept; its trailing FORWARD REJECT is removed (it blocks Docker after a reload).",
             '*filter', ':INPUT ACCEPT [0:0]', ':FORWARD ACCEPT [0:0]', ':OUTPUT ACCEPT [0:0]',
             ':InstanceServices - [0:0]', ':DOCKER-USER - [0:0]', *INPUT_RULES,
             '-A OUTPUT -d 169.254.0.0/16 -j InstanceServices']
    for match in INSTANCE_SERVICES:
        lines.append(f'-A InstanceServices {match} -m comment --comment "{ORACLE_COMMENT}" -j ACCEPT')
    for match, action in zip(INSTANCE_SERVICES_REJECT[::2], INSTANCE_SERVICES_REJECT[1::2]):
        lines.append(f'-A InstanceServices {match} -m comment --comment "{ORACLE_COMMENT}" {action}')
    lines += docker_user_rules(config, allowed_cidrs)
    lines.append('COMMIT')
    return '\n'.join(lines) + '\n'


def daemon_json(config):
    return json.dumps(config['daemon'], indent=2, sort_keys=True) + '\n'


def docker_list(config):
    apt = config['docker_apt']
    return f"deb [arch={apt['architecture']} signed-by={KEYRING}] {apt['repository']} {apt['suite']} stable\n"


def containerd_config(config):
    return f"disabled_plugins = [\"cri\"]\nroot = \"{config['data_volume']['containerd_root']}\"\n"


def data_units_conf(config):
    return f"[Unit]\nRequiresMountsFor={config['data_volume']['mount']}\n"


def journald_conf(config):
    return f"[Journal]\nSystemMaxUse={config['journald_system_max_use']}\n"


def swap_sysctl(config):
    return f"vm.swappiness={config['swappiness']}\n"


def b64(text):
    return base64.b64encode(text.encode()).decode()


def converge_script(config, allowed_cidrs):
    """One root shell script. Every step compares first and prints `changed=<step>` only when it changed something."""
    pins = ' '.join(f'{name}={version}' for name, version in config['packages'].items())
    names = ' '.join(config['packages'])
    root = config['layout_root']
    dv = config['data_volume']
    return f'''set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
put() {{ # put <path> <mode> <base64>: write only when the bytes differ
  local new; new="$(mktemp)"; echo "$3" | base64 -d > "$new"
  if [ -f "$1" ] && cmp -s "$new" "$1"; then rm -f "$new"; return 1; fi
  install -D -m "$2" -o root -g root "$new" "$1"; rm -f "$new"; return 0
}}
# 1. firewall first, so Docker builds its chains on top of the final rules when it (re)starts below.
# Oracle's image sets IPTABLES_RESTORE_NOFLUSH=yes, so `netfilter-persistent reload` appends to the live tables
# (observed 2026-12-01: INPUT doubled, FORWARD REJECT kept). Boot loads onto empty tables, so the file is right for
# boot; live rules are applied here with a flushing restore of the filter table, then Docker rebuilds its chains.
live_ok=1
[ "$(iptables -S INPUT | grep '^-A' || true)" = "$(echo {b64(chr(10).join(INPUT_RULES))} | base64 -d)" ] || live_ok=0
[ "$(iptables -S DOCKER-USER 2>/dev/null | grep '^-A' || true)" = "$(echo {b64(chr(10).join(docker_user_rules(config, allowed_cidrs)))} | base64 -d)" ] || live_ok=0
iptables -S FORWARD | grep -qx -- '-A FORWARD -j REJECT --reject-with icmp-host-prohibited' && live_ok=0
if put {RULES_V4} 0640 {b64(rules_v4(config, allowed_cidrs))} || [ $live_ok = 0 ]; then
  iptables-restore < {RULES_V4}
  echo changed=firewall
  if systemctl is-active --quiet docker; then systemctl restart docker; echo changed=docker_restart_after_firewall; fi
fi
# 2. Docker apt repository, key verified by fingerprint before it is trusted
if [ ! -f {KEYRING} ] || [ "$(gpg --show-keys --with-colons {KEYRING} 2>/dev/null | awk -F: '$1=="fpr"{{print $10; exit}}')" != "{config['docker_apt']['key_fingerprint']}" ]; then
  key="$(mktemp)"; curl -fsSL {config['docker_apt']['key_url']} -o "$key"
  got="$(gpg --show-keys --with-colons "$key" | awk -F: '$1=="fpr"{{print $10; exit}}')"
  [ "$got" = "{config['docker_apt']['key_fingerprint']}" ] || {{ echo error=docker_key_fingerprint >&2; exit 3; }}
  install -D -m 0644 "$key" {KEYRING}; rm -f "$key"; echo changed=docker_key
fi
if put {DOCKER_LIST} 0644 {b64(docker_list(config))}; then apt-get update -qq; echo changed=docker_repository; fi
# 3. exact Docker packages, held
want="{pins}"; differ=0
for pair in $want; do n="${{pair%%=*}}"; v="${{pair#*=}}"
  [ "$(dpkg-query -W -f='${{Version}}' "$n" 2>/dev/null || true)" = "$v" ] || differ=1; done
if [ $differ = 1 ]; then
  apt-mark unhold {names} >/dev/null 2>&1 || true
  apt-get update -qq; apt-get install -y -qq --allow-downgrades $want >/dev/null
  echo changed=docker_packages
fi
for n in {names}; do apt-mark showhold | grep -qx "$n" || {{ apt-mark hold "$n" >/dev/null; echo changed=hold_$n; }}; done
# 4b. data volume (H7): format only a device that is provably empty, mount it by UUID, move Docker and containerd onto it.
mnt={dv['mount']}
dev="$(readlink -f /dev/disk/by-id/wwn-{dv['wwn']})"
[ -b "$dev" ] || {{ echo error=data_volume_device_absent >&2; exit 5; }}
if ! findmnt -rn -S "$dev" -T "$mnt" >/dev/null 2>&1; then
  if [ -z "$(blkid -s TYPE -o value "$dev" 2>/dev/null)" ]; then
    [ -z "$(wipefs -n "$dev")" ] && [ "$(lsblk -n "$dev" | wc -l)" = 1 ] && ! findmnt -rn -S "$dev" >/dev/null || {{ echo error=data_volume_not_empty >&2; exit 5; }}
    mkfs.{dv['fstype']} -q -L {dv['label']} -m 0 "$dev"; echo changed=data_volume_format
  elif [ "$(blkid -s LABEL -o value "$dev")" != {dv['label']} ]; then echo error=data_volume_foreign_filesystem >&2; exit 5
  fi
  uuid="$(blkid -s UUID -o value "$dev")"
  tmp=/mnt/maps-data-new; install -d -m 0755 $tmp; mount "$dev" $tmp
  # live-restore keeps containers running through a Docker stop, so stop them first: copying a running database's files
  # gives an unclean copy (3 Dec 2026: the first deploy after the move found the database unhealthy).
  if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
    docker ps -q | xargs -r docker stop -t 120 >/dev/null
    [ -z "$(docker ps -q)" ] || {{ echo error=data_volume_containers_running >&2; exit 5; }}
  fi
  systemctl stop docker.socket docker containerd 2>/dev/null || true
  ! pgrep -x containerd-shim-runc-v2 >/dev/null || {{ echo error=data_volume_shims_running >&2; exit 5; }}
  [ -d $mnt ] && cp -a $mnt/. $tmp/
  for pair in /var/lib/docker:docker /var/lib/containerd:containerd; do src="${{pair%%:*}}"; name="${{pair##*:}}"
    install -d -m 0711 $tmp/$name; [ -d "$src" ] && cp -a "$src"/. $tmp/$name/; done
  umount $tmp
  [ -d $mnt ] && [ ! -e $mnt.premount ] && mv $mnt $mnt.premount
  install -d -m 0755 $mnt
  grep -q "^UUID=$uuid " /etc/fstab || echo "UUID=$uuid $mnt {dv['fstype']} defaults,noatime,nofail,_netdev 0 2" >> /etc/fstab
  systemctl daemon-reload; mount "$mnt"
  findmnt -rn -S "UUID=$uuid" -T "$mnt" >/dev/null || {{ echo error=data_volume_mount >&2; exit 5; }}
  for pair in /var/lib/docker /var/lib/containerd; do [ -d "$pair" ] && [ ! -e "$pair.premove" ] && mv "$pair" "$pair.premove"; done
  echo changed=data_volume_mount
  moved=1
fi
for u in docker containerd; do put {DATA_UNITS.format('$u')} 0644 {b64(data_units_conf(config))} && echo changed=data_unit_$u; done
if put {CONTAINERD_CONFIG} 0644 {b64(containerd_config(config))} || [ "${{moved:-0}}" = 1 ]; then
  systemctl daemon-reload; systemctl restart containerd; echo changed=containerd_root
fi
if [ "${{moved:-0}}" = 1 ]; then put /etc/docker/daemon.json 0644 {b64(daemon_json(config))} || true; systemctl restart docker; echo changed=docker_data_root; fi
# 5. daemon configuration
if put /etc/docker/daemon.json 0644 {b64(daemon_json(config))}; then systemctl restart docker; echo changed=daemon_json; fi
systemctl is-enabled --quiet docker || {{ systemctl enable --now docker >/dev/null 2>&1; echo changed=docker_enabled; }}
# 6. swap
want_kib=$(({config['swap_mib']}*1024))
if [ ! -f {SWAPFILE} ] || [ "$(($(stat -c %s {SWAPFILE})/1024))" != "$want_kib" ]; then
  swapoff {SWAPFILE} 2>/dev/null || true; rm -f {SWAPFILE}
  fallocate -l {config['swap_mib']}M {SWAPFILE}; chmod 0600 {SWAPFILE}; mkswap {SWAPFILE} >/dev/null; echo changed=swapfile
fi
[ "$(stat -c %a {SWAPFILE})" = 600 ] || {{ chmod 0600 {SWAPFILE}; echo changed=swap_mode; }}
swapon --show=NAME --noheadings | grep -qx {SWAPFILE} || {{ swapon {SWAPFILE}; echo changed=swapon; }}
grep -qE '^{SWAPFILE}\\s' /etc/fstab || {{ echo '{SWAPFILE} none swap sw 0 0' >> /etc/fstab; echo changed=fstab; }}
if put {SWAP_SYSCTL} 0644 {b64(swap_sysctl(config))}; then sysctl -q -p {SWAP_SYSCTL}; echo changed=swappiness; fi
# 7. journald
if put {JOURNALD} 0644 {b64(journald_conf(config))}; then systemctl restart systemd-journald; echo changed=journald; fi
# 8. no crash reports
if put {APPORT} 0644 {b64('enabled=0' + chr(10))}; then systemctl disable --now apport >/dev/null 2>&1 || true; echo changed=apport_off; fi
put {CRASH_SYSCTL} 0644 {b64('kernel.core_pattern=' + CRASH_PATTERN + chr(10))} || true
[ "$(cat /proc/sys/kernel/core_pattern)" = '{CRASH_PATTERN}' ] || {{ sysctl -q -p {CRASH_SYSCTL}; echo changed=core_pattern; }}
# 9. layout: compose reads ${{MAPS_RUNTIME_DIR}}/private and ${{MAPS_REPO_ROOT}}/deploy (deploy/compose.production.json)
for d in runtime repo backups; do [ -d {root}/$d ] || {{ install -d -o root -g root -m 0755 {root}/$d; echo changed=layout_$d; }}; done
[ -d {root}/runtime/private ] || {{ install -d -o root -g root -m 0700 {root}/runtime/private; echo changed=layout_private; }}
[ "$(stat -c %a:%U:%G {root}/runtime/private)" = 700:root:root ] || {{ chown root:root {root}/runtime/private; chmod 0700 {root}/runtime/private; echo changed=private_mode; }}
if [ -d {root}/private ]; then rmdir {root}/private && echo changed=removed_unused_private; fi
'''


# Facts the checks read, one `key=value` (base64 where multi-line) per line. Read-only.
STATE = r'''set -u
kv(){ printf '%s=%s\n' "$1" "$2"; }
b(){ printf '%s=%s\n' "$1" "$(printf '%s' "$2" | base64 -w0)"; }
kv docker_version "$(docker version --format '{{.Server.Version}}' 2>/dev/null || echo none)"
kv compose_version "$(docker compose version --short 2>/dev/null || echo none)"
b package_versions "$(dpkg-query -W -f='${Package}=${Version}\n' docker-ce docker-ce-cli containerd.io docker-compose-plugin 2>/dev/null)"
b held "$(apt-mark showhold)"
kv daemon_json "$(base64 -w0 /etc/docker/daemon.json 2>/dev/null)"
kv data_mount "$(findmnt -rn -T /opt/maps/data -o SOURCE,FSTYPE,TARGET 2>/dev/null | tr ' ' ,)"
kv data_wwn "$(lsblk -dn -o WWN "$(findmnt -rn -T /opt/maps/data -o SOURCE 2>/dev/null)" 2>/dev/null)"
kv data_fstab "$(awk -v u="$(blkid -s UUID -o value "$(findmnt -rn -T /opt/maps/data -o SOURCE 2>/dev/null)" 2>/dev/null)" '$1=="UUID="u && $2=="/opt/maps/data" && $4 ~ /_netdev/' /etc/fstab | wc -l)"
kv docker_root "$(docker info --format '{{.DockerRootDir}}' 2>/dev/null)"
kv containerd_root "$(containerd config dump 2>/dev/null | sed -n 's/^root = ['"'"'"]\(.*\)['"'"'"]$/\1/p')"
kv swap_kib "$(awk '/SwapTotal/{print $2}' /proc/meminfo)"
kv swapfile_mode "$(stat -c %a /swapfile 2>/dev/null || echo none)"
kv swap_fstab "$(grep -cE '^/swapfile\s' /etc/fstab)"
kv swappiness "$(cat /proc/sys/vm/swappiness)"
b forward "$(iptables -S FORWARD)"
b docker_user "$(iptables -S DOCKER-USER 2>/dev/null)"
b input "$(iptables -S INPUT)"
kv rules_v4 "$(base64 -w0 /etc/iptables/rules.v4 2>/dev/null)"
kv default_interface "$(ip -o -4 route show default | awk '{print $5; exit}')"
kv ipv6_global "$(ip -6 -o addr show scope global | wc -l)"
kv private_mode "$(stat -c %a:%U:%G /opt/maps/runtime/private 2>/dev/null || echo none)"
kv layout_dirs "$(for d in runtime repo backups; do [ -d /opt/maps/$d ] && printf '%s,' $d; done; [ -e /opt/maps/private ] && printf stray-private,)"
kv journald_max "$(systemd-analyze cat-config systemd/journald.conf 2>/dev/null | awk -F= '/^SystemMaxUse=/{v=$2} END{print v}')"
kv core_pattern "$(cat /proc/sys/kernel/core_pattern)"
kv apport "$(grep -E '^ *enabled *=' /etc/default/apport 2>/dev/null | tail -1 | tr -d ' ')"
kv boot_id "$(cat /proc/sys/kernel/random/boot_id)"
'''


def network_check_script(config):
    """Two containers on a fresh user network: one serves, one fetches it; one fetches from the internet (egress through
    FORWARD). Everything it creates carries a run-unique name and is removed on exit."""
    tag = secrets.token_hex(4)
    image = config['network_check_image']
    return f'''set -eu
n=maps-netcheck-{tag}
cleanup(){{ docker rm -f $n-server $n-client >/dev/null 2>&1 || true; docker network rm $n >/dev/null 2>&1 || true; }}
trap cleanup EXIT
docker pull -q {image} >/dev/null
docker network create $n >/dev/null
docker run -d --name $n-server --network $n {image} caddy file-server --root /usr/share/caddy --listen :8080 >/dev/null
for i in $(seq 1 20); do docker run --rm --network $n {image} wget -q -T 2 -O - http://$n-server:8080/ >/dev/null 2>&1 && break; sleep 0.5; done
docker run --rm --name $n-client --network $n {image} wget -q -T 5 -O - http://$n-server:8080/ | grep -qi caddy && echo inter_container=ok
docker run --rm --network $n {image} wget -q -T 10 -O /dev/null https://download.docker.com/ && echo egress=ok
'''


def facts_from(text):
    facts = {}
    for line in text.splitlines():
        key, sep, value = line.partition('=')
        if sep:
            facts[key] = value
    return facts


def decoded(facts, key):
    return base64.b64decode(facts.get(key, '')).decode()


def checks(config, allowed_cidrs, facts, network):
    """Named assertions -> bool. Pure: everything comes from `facts`/`network`, so tests feed it recorded states."""
    packages = dict(line.split('=', 1) for line in decoded(facts, 'package_versions').splitlines() if '=' in line)
    held = set(decoded(facts, 'held').split())
    forward = decoded(facts, 'forward').splitlines()
    try:
        daemon = json.loads(decoded(facts, 'daemon_json') or 'null')
    except ValueError:
        daemon = None
    persisted = decoded(facts, 'rules_v4')
    return {
        'docker_version': facts.get('docker_version') == config['docker_server_version'],
        'compose_version': facts.get('compose_version') == config['compose_version'],
        'packages_pinned': packages == config['packages'],
        'packages_held': set(config['packages']) <= held,
        'daemon_json': daemon == config['daemon'],
        'data_volume': facts.get('data_mount') == f"{facts.get('data_mount', '').split(',')[0]},{config['data_volume']['fstype']},{config['data_volume']['mount']}"
                       and facts.get('data_mount', '').startswith('/dev/') and facts.get('data_wwn') == config['data_volume']['wwn']
                       and facts.get('data_fstab') == '1',
        'data_roots': facts.get('docker_root') == config['daemon']['data-root']
                      and facts.get('containerd_root') == config['data_volume']['containerd_root'],
        'swap': abs(int(facts.get('swap_kib') or 0) - config['swap_mib'] * 1024) <= 1024
                and facts.get('swapfile_mode') == '600' and facts.get('swap_fstab') == '1',
        'swappiness': facts.get('swappiness') == str(config['swappiness']),
        'forward_reject_absent': not any(rule.startswith('-A FORWARD') and '-j REJECT' in rule
                                         and ' -i ' not in rule and ' -o ' not in rule for rule in forward),
        'docker_user_policy': [r for r in decoded(facts, 'docker_user').splitlines() if r.startswith('-A')]
                              == docker_user_rules(config, allowed_cidrs),
        'input_ports': [r for r in decoded(facts, 'input').splitlines() if r.startswith('-A')] == INPUT_RULES,
        'rules_persisted': persisted == rules_v4(config, allowed_cidrs),
        'external_interface': facts.get('default_interface') == config['external_interface'],
        'no_global_ipv6': facts.get('ipv6_global') == '0',
        'layout': facts.get('private_mode') == '700:root:root' and facts.get('layout_dirs') == 'runtime,repo,backups,',
        'journald': facts.get('journald_max') == config['journald_system_max_use'],
        'no_crash_reports': facts.get('core_pattern') == CRASH_PATTERN and facts.get('apport') == 'enabled=0',
        'container_network': network.get('inter_container') == 'ok' and network.get('egress') == 'ok',
    }


def evaluate(target, config, allowed_cidrs):
    facts = facts_from(remote.run(target, STATE, 'host_setup', 'state', timeout=60, root=True))
    try:
        network = facts_from(remote.run(target, network_check_script(config), 'host_setup', 'container_network',
                                        timeout=240, root=True))
    except remote.RemoteError:
        network = {}
    return facts, checks(config, allowed_cidrs, facts, network)


def receipt(kind, config, changed, results, facts):
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    out = remote.ROOT/'evidence/deploy/oracle-staging/host'/f'{stamp}-{kind}.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(dict(
        schema_version=1, kind=kind, captured_utc=stamp, config_sha256=hashlib.sha256(CONFIG.read_bytes()).hexdigest(),
        changed=changed, checks=results, failed=sorted(k for k, ok in results.items() if not ok),
        boot_id=facts.get('boot_id'), docker_version=facts.get('docker_version'),
        compose_version=facts.get('compose_version')), indent=2) + '\n')
    return out


def report(results):
    failed = sorted(name for name, ok in results.items() if not ok)
    for name in sorted(results):
        print(f"{'ok  ' if results[name] else 'FAIL'} {name}")
    return 2 if failed else 0


def wait_for_reboot(target, previous_boot, seconds=300):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        time.sleep(10)
        try:
            boot = facts_from(remote.run(target, 'cat /proc/sys/kernel/random/boot_id | sed s/^/boot_id=/', 'host_setup',
                                         'reboot_wait', timeout=20)).get('boot_id')
        except remote.RemoteError:
            continue
        if boot and boot != previous_boot:
            return True
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--reboot-check', action='store_true')
    args = parser.parse_args()
    config = load_config()
    try:
        allowed = cloudflare_ranges.pinned(config)
    except ValueError as failure:
        print(f'host_setup refused: {failure}', file=sys.stderr)
        return 1
    try:
        target = remote.load_target()
        changed = []
        if args.reboot_check:
            before = facts_from(remote.run(target, STATE, 'host_setup', 'state', timeout=60, root=True))['boot_id']
            try:
                remote.run(target, 'systemctl reboot', 'host_setup', 'reboot', timeout=30, root=True)
            except remote.RemoteError:
                pass  # the connection may drop as the host goes down
            if not wait_for_reboot(target, before):
                print('host did not come back with a new boot id within 300 s', file=sys.stderr)
                return 1
            # Docker and the firewall start after SSH; give units a bounded settle time before judging them.
            time.sleep(20)
        elif not args.check:
            output = remote.run(target, converge_script(config, allowed), 'host_setup', 'converge', timeout=900, root=True)
            changed = [line.split('=', 1)[1] for line in output.splitlines() if line.startswith('changed=')]
            print('changed:', changed)
        facts, results = evaluate(target, config, allowed)
    except remote.RemoteError as failure:
        print(f'host_setup failed: {failure.kind}', file=sys.stderr)
        return 1
    kind = 'reboot-check' if args.reboot_check else 'check' if args.check else 'converge'
    print(receipt(kind, config, changed, results, facts).relative_to(remote.ROOT))
    return report(results)


if __name__ == '__main__':
    sys.exit(main())
