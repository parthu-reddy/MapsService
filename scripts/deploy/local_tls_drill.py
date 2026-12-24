#!/usr/bin/env python3
"""P15-T020 on this machine: the live proxy file with good, renewed, expired, foreign and wrong-name origin certificates.

    python3 scripts/deploy/local_tls_drill.py --out FILE

It runs the published proxy image already on this machine with deploy/Caddyfile.cloudflare, throwaway certificates and a
strict client that stands where Cloudflare's Full (strict) check stands. While a certificate is bad the strict client must
refuse, and plain HTTP must answer only a redirect to the same address on HTTPS: never a page, never an API answer. After
a renewal the new serial is served and the page answers again. It does not use the live site, DNS or a real certificate;
how Cloudflare itself behaves with a bad origin certificate is a separate, user-approved live step (DECISIONS R9).
"""
import argparse
import http.client
import json
import secrets
import socket
import ssl
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/recovery'))
import isolated_stack  # noqa: E402

HOST = 'maps.drill.test'
PATHS = ('/', '/api/v1/areas', '/api/v1/maps-session/session?next=https://elsewhere.test/', '//elsewhere.test/%2e%2e')


def run(*args, check=True):
    done = subprocess.run([str(a) for a in args], capture_output=True, text=True, timeout=60)
    if check and done.returncode:
        raise SystemExit(f'{args[0]} {args[1]} failed: {done.stderr[-400:]}')
    return done.stdout.strip()


def authority(folder, name):
    run('openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-keyout', folder/f'{name}.key', '-subj', f'/CN={name}', '-days', '2', '-out', folder/f'{name}.pem',
        '-addext', 'basicConstraints=critical,CA:TRUE', '-addext', 'keyUsage=critical,keyCertSign')


def issue(folder, ca, host=HOST, dates=('-days', '1')):
    """Puts a new origin certificate in place the way a renewal does: written beside the old one, then moved over it."""
    (folder/'ext').write_text(f'basicConstraints=critical,CA:FALSE\nsubjectAltName=DNS:{host}\nextendedKeyUsage=serverAuth\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid\n')
    run('openssl', 'req', '-new', '-newkey', 'rsa:2048', '-nodes', '-keyout', folder/'new.key', '-subj', f'/CN={host}', '-out', folder/'new.csr')
    run('openssl', 'x509', '-req', '-in', folder/'new.csr', '-CA', folder/f'{ca}.pem', '-CAkey', folder/f'{ca}.key', '-set_serial', '0x'+secrets.token_hex(12),
        '-extfile', folder/'ext', *dates, '-out', folder/'new.crt')
    serial = run('openssl', 'x509', '-noout', '-serial', '-in', folder/'new.crt').split('=')[1]
    for kind in ('crt', 'key'):
        (folder/f'new.{kind}').chmod(0o644)
        (folder/f'new.{kind}').replace(folder/'run'/f'origin.{kind}')
    return serial


def https(folder, port, path):
    """The strict client: trusted authority, right name, current dates, or no answer at all."""
    context = ssl.create_default_context(cafile=str(folder/'origin-ca.pem'))
    try:
        with socket.create_connection(('127.0.0.1', port), timeout=5) as plain, context.wrap_socket(plain, server_hostname=HOST) as secure:
            serial = secure.getpeercert()['serialNumber']
            secure.sendall(f'GET {path} HTTP/1.1\r\nHost: {HOST}\r\nConnection: close\r\n\r\n'.encode())
            return dict(status=int(secure.makefile('rb').readline().split()[1]), serial=serial)
    except ssl.SSLCertVerificationError as refused:
        return dict(refused=refused.verify_message)


def plain(port, path):
    connection = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
    connection.request('GET', path, headers={'Host': HOST})
    answer = connection.getresponse()
    return dict(status=answer.status, location=answer.getheader('Location'), body_bytes=len(answer.read()))


def only_redirects(port):
    answers = {path: plain(port, path) for path in PATHS}
    return all(a['status'] == 301 and a['location'].startswith(f'https://{HOST}/') and a['body_bytes'] == 0 for a in answers.values()), answers


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    image, name = isolated_stack.local_image('caddy'), 'maps-tls-drill-'+secrets.token_hex(4)
    checks, rows = {}, []
    with tempfile.TemporaryDirectory(prefix='maps-tls-drill-', dir=ROOT/'.tools') as raw:
        folder = Path(raw)
        (folder/'run').mkdir()
        (folder/'web').mkdir()
        (folder/'web/index.html').write_text('<!doctype html>drill page')
        for ca in ('origin-ca', 'foreign-ca'):
            authority(folder, ca)
        first = issue(folder, 'origin-ca')
        try:
            run('docker', 'run', '--detach', '--name', name, '--pull', 'never', '--read-only', '--cap-drop', 'ALL', '--cap-add', 'NET_BIND_SERVICE', '--tmpfs', '/config', '--tmpfs', '/data',
                '-e', 'MAPS_PUBLIC_HOST='+HOST, '-e', 'MAPS_CLOUDFLARE_RANGES=192.0.2.0/24', '-p', '127.0.0.1::80', '-p', '127.0.0.1::443',
                '-v', f'{ROOT}/deploy/Caddyfile.cloudflare:/etc/caddy/Caddyfile:ro', '-v', f'{folder}/run:/run/maps:ro', '-v', f'{folder}/web:/srv:ro', image['image'])

            def ports():
                return [int(run('docker', 'port', name, f'{p}/tcp').splitlines()[0].rsplit(':', 1)[1]) for p in (80, 443)]

            def step(label, serial, refusal=None):
                # The proxy reads the certificate at start; a deploy that changes it restarts only the proxy.
                if rows:
                    run('docker', 'restart', '--time', '5', name)
                started = time.monotonic()
                while True:
                    try:
                        web, secure = ports()
                        plain(web, '/')
                        page = https(folder, secure, '/')
                        break
                    except (OSError, IndexError, http.client.HTTPException, SystemExit):
                        if time.monotonic()-started > 20:
                            raise SystemExit('the proxy did not answer: '+run('docker', 'logs', '--tail', '5', name, check=False))
                        time.sleep(0.2)
                safe, answers = only_redirects(web)
                api = https(folder, secure, '/api/v1/areas')
                checks[label+'_http_only_redirects'] = safe
                if not refusal:
                    checks[label+'_served'] = page.get('status') == 200 and int(page['serial'], 16) == int(serial, 16) and api.get('status') == 502  # no gateway here
                else:
                    checks[label+'_refused'] = refusal in page.get('refused', '') and refusal in api.get('refused', '')
                rows.append(dict(step=label, issued_serial=serial, page=page, api=api, http=answers))

            step('first_certificate', first)
            step('expired', issue(folder, 'origin-ca', dates=('-not_before', '20260101000000Z', '-not_after', '20260201000000Z')), 'expired')
            step('foreign_authority', issue(folder, 'foreign-ca'), 'unable to get local issuer')
            step('wrong_name', issue(folder, 'origin-ca', host='other.drill.test'), 'not valid for')
            renewed = issue(folder, 'origin-ca')
            step('renewed', renewed)
            checks['serial_changed'] = renewed != first
        finally:
            run('docker', 'rm', '--force', '--volumes', name, check=False)
    result = dict(scenario='P15-T020', scope='isolated proxy; not the live site, DNS or Cloudflare', image=image, at=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                  checks=checks, steps=rows, passed=all(checks.values()))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=1)+'\n')
    print(json.dumps(dict(passed=result['passed'], checks=checks, refusals={r['step']: r['page'].get('refused') for r in rows if 'refused' in r['page']}), indent=1))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
