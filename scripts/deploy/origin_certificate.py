#!/usr/bin/env python3
"""Verify and install the user-supplied Cloudflare Origin certificate, then remove its local key."""
import base64
import hashlib
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import remote  # noqa: E402

ROOT = remote.ROOT
CONFIG = ROOT/'config/deploy/oracle-staging.json'
RESOURCES = ROOT/'docs/deployment/OracleStagingDeployment/Phase8_CloudflareIngress/HumanResponsibility/resources'


def openssl(*args, input=None):
    return subprocess.run(['openssl', *args], input=input, capture_output=True, check=True).stdout


def public_key_digest(data, certificate=False):
    args = ('x509', '-pubkey', '-noout') if certificate else ('pkey', '-pubout')
    public = openssl(*args, input=data)
    return hashlib.sha256(openssl('pkey', '-pubin', '-outform', 'DER', input=public)).hexdigest()


def subject_names(text):
    """The exact subjectAltName entries `openssl x509 -ext subjectAltName` printed, as a set."""
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if line.strip().startswith('X509v3 Subject Alternative Name') and index + 1 < len(lines):
            return {entry.strip() for entry in lines[index + 1].split(',') if entry.strip()}
    return set()


def check(certificate, key, host):
    """Refuse anything but a Cloudflare Origin CA certificate naming exactly `host`, with more than 30 days left,
    whose public key is the supplied key's."""
    issuer = openssl('x509', '-noout', '-issuer', input=certificate).decode()
    if 'cloudflare origin' not in issuer.lower():
        raise ValueError('certificate is not issued by the Cloudflare Origin CA')
    if f'DNS:{host}' not in subject_names(openssl('x509', '-noout', '-ext', 'subjectAltName', input=certificate).decode()):
        raise ValueError(f'certificate does not name {host}')
    try:
        openssl('x509', '-checkend', str(30*86400), '-noout', input=certificate)
    except subprocess.CalledProcessError:
        raise ValueError('certificate expires within 30 days') from None
    if public_key_digest(certificate, True) != public_key_digest(key):
        raise ValueError('private key does not match certificate')


def install(target, certificate, key, host):
    check(certificate, key, host)
    payload = base64.b64encode(certificate).decode(), base64.b64encode(key).decode()
    script = f'''set -eu
umask 077
install -d -m 0700 /opt/maps/runtime/private
printf '%s' '{payload[0]}' | base64 -d > /opt/maps/runtime/private/origin.crt.new
printf '%s' '{payload[1]}' | base64 -d > /opt/maps/runtime/private/origin.key.new
chmod 0644 /opt/maps/runtime/private/origin.crt.new
chmod 0400 /opt/maps/runtime/private/origin.key.new
mv -f /opt/maps/runtime/private/origin.crt.new /opt/maps/runtime/private/origin.crt
mv -f /opt/maps/runtime/private/origin.key.new /opt/maps/runtime/private/origin.key
'''
    remote.run(target, script, 'origin_certificate', 'install', root=True, retain_stderr=False)
    return hashlib.sha256(certificate).hexdigest(), hashlib.sha256(key).hexdigest()


def main():
    certificate_path, key_path = RESOURCES/'maps-origin.crt', RESOURCES/'maps-origin.key'
    certificate, key = certificate_path.read_bytes(), key_path.read_bytes()
    host = json.loads(CONFIG.read_text())['public_hostname']
    try:
        cert_hash, key_hash = install(remote.load_target(), certificate, key, host)
    except ValueError as failure:
        print(f'refused: {failure}', file=sys.stderr)
        return 2
    key_path.unlink()
    print(f'installed origin certificate; certificate_sha256={cert_hash}; key_sha256={key_hash}; local_key_deleted=true')
    # The proxy bind-mounts these files by inode; `up` sees the new files in its generation and recreates the stack.
    print('next: python3 scripts/deploy/stack.py up && python3 scripts/deploy/stack.py verify')
    return 0


if __name__ == '__main__':
    sys.exit(main())
