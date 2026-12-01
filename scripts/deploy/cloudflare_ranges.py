#!/usr/bin/env python3
"""Pin and check Cloudflare's published IPv4 ranges for Maps public ingress."""
import argparse
import hashlib
import ipaddress
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT/'config/deploy/oracle-staging.json'
URL = 'https://www.cloudflare.com/ips-v4'


def fetch(url=URL):
    request = urllib.request.Request(url, headers={'User-Agent': 'Maps deployment range pinning'})
    text = urllib.request.urlopen(request, timeout=20).read().decode()
    ranges = [str(ipaddress.ip_network(line)) for line in text.splitlines() if line.strip()]
    if not ranges or any(network.version != 4 for network in map(ipaddress.ip_network, ranges)):
        raise ValueError('Cloudflare returned no valid IPv4 ranges')
    return ranges


def pinned(config):
    return list(config['cloudflare_ipv4'])


def document(ranges):
    return '\n'.join(ranges) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--update', action='store_true')
    args = parser.parse_args()
    config = json.loads(CONFIG.read_text())
    ranges = fetch()
    digest = hashlib.sha256(document(ranges).encode()).hexdigest()
    if args.update:
        config['cloudflare_ipv4'] = ranges
        config['cloudflare_ipv4_sha256'] = digest
        CONFIG.write_text(json.dumps(config, indent=2) + '\n')
        print(f'pinned {len(ranges)} ranges sha256={digest}')
        return 0
    expected = config.get('cloudflare_ipv4')
    matches = expected == ranges and config.get('cloudflare_ipv4_sha256') == digest
    if args.check:
        print(f"{'ok' if matches else 'FAIL'} cloudflare_ipv4_ranges sha256={digest}")
        return 0 if matches else 2
    print(document(ranges), end='')
    return 0


if __name__ == '__main__':
    sys.exit(main())
