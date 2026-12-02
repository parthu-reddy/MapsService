#!/usr/bin/env python3
"""Verify and install the user-supplied Cloudflare Origin certificate, then remove its local key."""
import base64
import hashlib
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import remote  # noqa: E402

ROOT = remote.ROOT
RESOURCES = ROOT/'docs/deployment/OracleStagingDeployment/Phase8_CloudflareIngress/HumanResponsibility/resources'


def openssl(*args, input=None):
    return subprocess.run(['openssl', *args], input=input, capture_output=True, check=True).stdout


def public_key_digest(data, certificate=False):
    args = ('x509', '-pubkey', '-noout') if certificate else ('pkey', '-pubout')
    public = openssl(*args, input=data)
    return hashlib.sha256(openssl('pkey', '-pubin', '-outform', 'DER', input=public)).hexdigest()


def install(target, certificate, key):
    text = certificate.decode()
    if 'cloudflare' not in openssl('x509', '-noout', '-issuer', input=certificate).decode().lower():
        raise ValueError('certificate is not issued by Cloudflare')
    san = openssl('x509', '-noout', '-ext', 'subjectAltName', input=certificate).decode()
    if 'DNS:maps.labouffe.in' not in san:
        raise ValueError('certificate lacks maps.labouffe.in')
    openssl('x509', '-checkend', str(30*86400), '-noout', input=certificate)
    if public_key_digest(certificate, True) != public_key_digest(key):
        raise ValueError('private key does not match certificate')
    payload = base64.b64encode(certificate).decode(), base64.b64encode(key).decode()
    script = f'''set -eu
install -d -m 0700 /opt/maps/runtime/private
printf '%s' '{payload[0]}' | base64 -d > /opt/maps/runtime/private/origin.crt.new
printf '%s' '{payload[1]}' | base64 -d > /opt/maps/runtime/private/origin.key.new
chmod 0644 /opt/maps/runtime/private/origin.crt.new
chmod 0400 /opt/maps/runtime/private/origin.key.new
mv /opt/maps/runtime/private/origin.crt.new /opt/maps/runtime/private/origin.crt
mv /opt/maps/runtime/private/origin.key.new /opt/maps/runtime/private/origin.key
'''
    remote.run(target, script, 'origin_certificate', 'install', root=True)
    return hashlib.sha256(certificate).hexdigest(), hashlib.sha256(key).hexdigest()


def main():
    certificate_path, key_path = RESOURCES/'maps-origin.crt', RESOURCES/'maps-origin.key'
    certificate, key = certificate_path.read_bytes(), key_path.read_bytes()
    cert_hash, key_hash = install(remote.load_target(), certificate, key)
    key_path.unlink()
    print(f'installed origin certificate; certificate_sha256={cert_hash}; key_sha256={key_hash}; local_key_deleted=true')
    return 0


if __name__ == '__main__':
    sys.exit(main())
