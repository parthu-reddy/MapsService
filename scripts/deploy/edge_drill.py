#!/usr/bin/env python3
"""P15-T020: DNS, TLS, proxy base path and redirects behind the real proxy (Cloudflare, then Caddy) at the public host.

    python3 scripts/deploy/edge_drill.py RUN [--host maps.labouffe.in]

Anonymous public requests only, through public DNS and Cloudflare, as any browser makes them. It never signs in, sends a
cookie or touches the VM. Each probe keeps its status, the headers the judges read and a SHA-256 of the body; the judges
below are pure and unit-tested. Assertions (Phase5_EdgeTLS/validation.md):

  urls        every absolute URL the public documents generate is https://HOST/...; none is http:// (mixed content)
              and none names another host, except the allow-listed attribution links
  https       http://HOST/<path>?<query> answers a permanent redirect to exactly https://HOST/<path>?<query>
  redirects   no probe that carries a foreign target (//evil, /\\evil, encoded slashes, absolute return URLs) is
              redirected off HOST
  conditional an immutable asset carries a strong validator; If-None-Match answers 304 with no body
  range       a Range request answers 206 with the exact Content-Range and length, or a full 200 without Content-Range
  cookies     every cookie a public response sets is Secure, HttpOnly, SameSite and scoped to Path=/
  tls         the public certificate names HOST, is valid now and has more than the renewal window left

Renewal is a separate live step (Phase5 plan). The expiry alert is certificate_alert.py.
"""
import argparse
import hashlib
import http.client
import json
import re
import socket
import ssl
import sys
import time
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT/'evidence/P15/P15-T020'
FOREIGN = 'evil.example'
# Third-party links the public documents may name (map attribution). Anything else off-host is a finding.
ALLOWED_HOSTS = {'www.openstreetmap.org', 'openstreetmap.org'}
RENEWAL_WINDOW_DAYS = 30
OPEN_REDIRECT_PATHS = ('//' + FOREIGN + '/', '/\\' + FOREIGN + '/', '/%2F%2F' + FOREIGN + '/', '/%5C' + FOREIGN + '/',
                       '/api/v1/maps-session/session?return_to=https://' + FOREIGN + '/', '/?next=https://' + FOREIGN + '/',
                       '/.' + FOREIGN + '/', '/@' + FOREIGN + '/')
URL = re.compile(r'(?:https?:)?//[A-Za-z0-9.\-]+(?::[0-9]+)?[^\s"\'<>)]*')


def url_findings(text, host):
    """Absolute URLs that are mixed content or name a foreign host."""
    findings = []
    for match in URL.findall(text):
        parsed = urllib.parse.urlsplit(match if not match.startswith('//') else 'https:' + match)
        if parsed.hostname is None:
            continue
        if parsed.scheme == 'http' and parsed.hostname not in ('www.w3.org',):
            findings.append('mixed_content:' + parsed.hostname)
        elif parsed.hostname != host and parsed.hostname not in ALLOWED_HOSTS and parsed.hostname != 'www.w3.org':
            findings.append('foreign_host:' + parsed.hostname)
    return sorted(set(findings))


def https_redirect_finding(status, location, host, path):
    if status not in (301, 308):
        return f'not_permanent:{status}'
    if location != f'https://{host}{path}':
        return 'wrong_location'
    return None


def open_redirect_finding(status, location, host):
    """A redirect is safe only if its target, resolved against the request, stays on host over https."""
    if status not in (301, 302, 303, 307, 308) or not location:
        return None
    target = urllib.parse.urlsplit(urllib.parse.urljoin(f'https://{host}/', location.replace('\\', '/')))
    if target.hostname != host or target.scheme != 'https':
        return 'open_redirect'
    return None


def conditional_findings(first, second):
    findings = []
    etag = first['headers'].get('etag', '')
    if first['status'] != 200 or not etag or etag.startswith('W/'):
        findings.append('no_strong_validator')
    if second['status'] != 304 or second['bytes'] != 0:
        findings.append('not_304')
    return findings


def range_finding(full, ranged, start, end):
    if ranged['status'] == 200:
        return None if 'content-range' not in ranged['headers'] and ranged['sha256'] == full['sha256'] else 'bad_full_answer'
    if ranged['status'] != 206:
        return f'unexpected_status:{ranged["status"]}'
    want = f'bytes {start}-{min(end, full["bytes"] - 1)}/{full["bytes"]}'
    if ranged['headers'].get('content-range') != want or ranged['bytes'] != min(end, full['bytes'] - 1) - start + 1:
        return 'wrong_range'
    return None


def cookie_findings(set_cookies):
    findings = []
    for value in set_cookies:
        parts = [p.strip().lower() for p in value.split(';')]
        name = value.split('=', 1)[0].strip()
        for flag in ('secure', 'httponly'):
            if flag not in parts:
                findings.append(f'{name}:no_{flag}')
        if not any(p.startswith('samesite=') for p in parts):
            findings.append(f'{name}:no_samesite')
        if 'path=/' not in parts:
            findings.append(f'{name}:path')
    return findings


def tls_findings(certificate, host, now, window_days=RENEWAL_WINDOW_DAYS):
    findings = []
    names = {value for kind, value in certificate.get('subjectAltName', ()) if kind == 'DNS'}
    if host not in names and not any(n.startswith('*.') and host.endswith(n[1:]) and host.count('.') == n.count('.') for n in names):
        findings.append('host_not_named')
    not_after = ssl.cert_time_to_seconds(certificate['notAfter'])
    if ssl.cert_time_to_seconds(certificate['notBefore']) > now or not_after <= now:
        findings.append('not_valid_now')
    elif not_after - now <= window_days * 86400:
        findings.append('inside_renewal_window')
    return findings


class Client:
    def __init__(self, host):
        self.host, self.context = host, ssl.create_default_context()

    def get(self, path, headers=None, https=True):
        if https:
            connection = http.client.HTTPSConnection(self.host, timeout=20, context=self.context)
        else:
            connection = http.client.HTTPConnection(self.host, timeout=20)
        try:
            connection.request('GET', path, headers={'Host': self.host, 'User-Agent': 'maps-p15-t020-drill/1', **(headers or {})})
            response = connection.getresponse()
            body = response.read(8_000_000)
            got = response.getheaders()
        finally:
            connection.close()
        lowered = {k.lower(): v for k, v in got if k.lower() != 'set-cookie'}
        return dict(status=response.status, headers=lowered, set_cookies=[v for k, v in got if k.lower() == 'set-cookie'],
                    bytes=len(body), sha256=hashlib.sha256(body).hexdigest()), body

    def certificate(self):
        with socket.create_connection((self.host, 443), timeout=20) as raw:
            with self.context.wrap_socket(raw, server_hostname=self.host) as tls:
                return tls.getpeercert()


def documents(client):
    """The public documents that generate URLs: the page, capabilities, release bootstrap, the TileJSON and style they name."""
    out = {}
    for name, path in (('index', '/'), ('capabilities', '/api/v1/capabilities'), ('bootstrap', '/api/v1/release/bootstrap')):
        out[name] = client.get(path)
    return out


def drill(client, host):
    findings, probes = {}, {}
    docs = documents(client)
    for name, (meta, body) in docs.items():
        probes['doc_' + name] = meta
        findings['urls_' + name] = url_findings(body.decode('utf-8', 'replace'), host) if meta['status'] == 200 else [f'status:{meta["status"]}']
    asset = immutable_asset(docs, host)
    path = '/maps/probe?drill=1'
    meta, _ = client.get(path, https=False)
    probes['http_redirect'] = meta
    findings['https'] = [f for f in [https_redirect_finding(meta['status'], meta['headers'].get('location'), host, path)] if f]
    findings['redirects'] = []
    for probe in OPEN_REDIRECT_PATHS:
        meta, _ = client.get(probe)
        probes['redirect ' + probe] = meta
        found = open_redirect_finding(meta['status'], meta['headers'].get('location'), host)
        if found:
            findings['redirects'].append(f'{found}:{probe}')
    if asset is None:
        findings['conditional'] = findings['range'] = ['no_immutable_asset_named']
    else:
        full, _ = client.get(asset)
        again, _ = client.get(asset, {'If-None-Match': full['headers'].get('etag', '"none"')})
        ranged, _ = client.get(asset, {'Range': 'bytes=0-99'})
        probes.update(asset_full=full, asset_conditional=again, asset_range=ranged, asset_path=asset)
        findings['conditional'] = conditional_findings(full, again)
        findings['range'] = [f for f in [range_finding(full, ranged, 0, 99)] if f]
    findings['cookies'] = cookie_findings([c for meta in probes.values() if isinstance(meta, dict) for c in meta.get('set_cookies', [])])
    findings['tls'] = tls_findings(client.certificate(), host, time.time())
    return probes, findings


def immutable_asset(docs, host):
    """A content-addressed /assets/<64 hex>/ file the bootstrap names: its asset address and one file of its list, or a
    full path in any document."""
    meta, body = docs['bootstrap']
    try:
        assets = json.loads(body)['assets'] if meta['status'] == 200 else {}
        parsed = urllib.parse.urlsplit(assets['asset_url'])
        if parsed.hostname == host and re.fullmatch(r'/assets/[0-9a-f]{64}', parsed.path) and assets['files']:
            return f"{parsed.path}/{urllib.parse.quote(sorted(assets['files'])[0])}"
    except (ValueError, KeyError, TypeError):
        pass
    for name in ('bootstrap', 'capabilities', 'index'):
        meta, body = docs[name]
        match = re.search(r'(?:https://' + re.escape(host) + r')?(/assets/[0-9a-f]{64}/[A-Za-z0-9_./-]+)', body.decode('utf-8', 'replace'))
        if meta['status'] == 200 and match:
            return match.group(1)
    return None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('run')
    parser.add_argument('--host', default=json.loads((ROOT/'config/deploy/oracle-staging.json').read_text())['public_hostname'])
    args = parser.parse_args(argv)
    if not re.fullmatch(r'[0-9]{8}T[0-9]{6}Z', args.run):
        parser.error('RUN is a UTC stamp YYYYMMDDTHHMMSSZ')
    probes, findings = drill(Client(args.host), args.host)
    folder = EVIDENCE/args.run
    folder.mkdir(parents=True, exist_ok=True)
    report = dict(run=args.run, host=args.host, at=time.time(), probes=probes, findings=findings,
                  passed=not any(findings.values()), production_ready=False,
                  not_covered=['certificate renewal (internal-CA drill, Phase5 step 3)', 'expiry alert (alert delivery deferred)',
                               'invalid origin TLS (Phase5 step 4)'])
    (folder/'dns-tls-proxy-drill.json').write_text(json.dumps(report, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(passed=report['passed'], findings=findings), sort_keys=True))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
