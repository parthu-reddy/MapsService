#!/usr/bin/env python3
"""P15-T020: the expiry alert for the public certificates. Exits 1, naming each finding, when one needs attention.

    python3 scripts/deploy/certificate_alert.py [--host maps.labouffe.in] [--warn-days 14]

Cloudflare serves one certificate for ECDSA clients and one for RSA clients, and they expire separately, so both are read,
with one anonymous TLS connection each. Cloudflare renews them by itself; a certificate with 14 days or fewer left means that
it has not. .github/workflows/certificate-alert.yml runs this. The certificate between Cloudflare and the server is not
visible from outside: `stack.py verify` checks it at every deploy (30 days).
"""
import argparse
import json
import socket
import ssl
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import edge_drill  # noqa: E402

WARN_DAYS = 14
KINDS = {'ecdsa': 'aECDSA', 'rsa': 'aRSA'}


def read(host, ciphers):
    context = ssl.create_default_context()
    context.maximum_version = ssl.TLSVersion.TLSv1_2  # only up to TLS 1.2 does the cipher choose the certificate
    context.set_ciphers(ciphers)
    with socket.create_connection((host, 443), timeout=20) as raw, context.wrap_socket(raw, server_hostname=host) as tls:
        return tls.getpeercert()


def judge(host, now, warn_days, reader=read):
    """One row a certificate. One that cannot be read or verified is a finding, never a pass."""
    rows = []
    for kind, ciphers in KINDS.items():
        try:
            certificate = reader(host, ciphers)
        except OSError as error:  # ssl.SSLError is one: an expired certificate fails here
            rows.append(dict(kind=kind, findings=['unreadable:' + type(error).__name__]))
            continue
        left = ssl.cert_time_to_seconds(certificate['notAfter']) - now
        rows.append(dict(kind=kind, not_after=certificate['notAfter'], days_left=int(left // 86400),
                         findings=edge_drill.tls_findings(certificate, host, now, warn_days)))
    return rows


def main(argv=None, reader=read, now=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--host', default=json.loads((edge_drill.ROOT/'config/deploy/oracle-staging.json').read_text())['public_hostname'])
    parser.add_argument('--warn-days', type=int, default=WARN_DAYS)
    args = parser.parse_args(argv)
    rows = judge(args.host, now or time.time(), args.warn_days, reader)
    print(json.dumps(dict(host=args.host, warn_days=args.warn_days, certificates=rows), indent=1))
    return 1 if any(row['findings'] for row in rows) else 0


if __name__ == '__main__':
    sys.exit(main())
