#!/usr/bin/env python3
"""E2E body admission on the owned PR 28 stack: verified HTTPS proxy -> ApiGateway -> Go edge -> Java.

Real OTP sign-in for a synthetic phone. For each body route class it checks, through the real
ingress chain:
  * declared overflow (Content-Length = limit+1): 413 PAYLOAD_TOO_LARGE and no identity work at the edge;
  * anonymous request at exactly the limit: 401 (admission passed, identity refused);
  * signed-in request at exactly the limit: reaches the domain handler, which refuses the
    non-JSON payload with its own code (never 413), after one identity decision;
  * signed-in streamed (chunked) overflow: 413 from the domain handler after identity;
  * a normal signed-in create still succeeds.
Identity work is counted from the edge's structured logs by request id. No credential, cookie
or OTP is written to the report.
"""
import http.client
import json
import os
import re
import secrets
import ssl
import subprocess
import sys
import time
from pathlib import Path

PROJECT = 'maps-review-p28e2e'
ROOT = Path(__file__).resolve().parents[4]
STATE = ROOT/'.tools/p28-e2e/local-identity/state.json'
PORT = json.loads(STATE.read_text())['port']
ORIGIN = f'https://localhost:{PORT}'
ID = '11111111-1111-4111-8111-111111111111'

# Route classes with their production limits (internal/edge with the PR 28 review fix).
# The last column is the ApiGateway envelope limit for the same route (MapsGatewayFilter maxBody on
# codex/maps-production-integration). Gateway >= edge everywhere, so an edge-sized body is never
# refused early; where the gateway is looser the edge's own header admission must answer.
ROUTES = [
    ('POST', '/api/v1/metadata/records', 65536, 'metadata.RecordBytes', 65536),
    ('POST', '/api/v1/saved-routes', 4096, 'httpapi.ObjectBytes', 8192),
    ('POST', f'/api/v1/saved-routes/{ID}/annotations', 400000, 'savedroutes.AnnotationBytes', 400000),
    ('POST', '/api/v1/roads/preview', 65536, 'httpapi.RoadObjectBytes', 65536),
    ('POST', '/api/v1/road-metadata/records', 65536, 'metadata.RecordBytes', 65536),
    ('POST', f'/api/v1/resource-grants/area/{ID}', 4096, 'httpapi.ObjectBytes', 8192),
    ('POST', f'/api/v1/resources/{ID}/export-jobs', 0, 'httpapi.EmptyBodyBytes', 8192),
    ('POST', '/api/v1/spatial/relations', 1 << 20, 'relations.ByteLimit', 1 << 20),
    ('POST', '/api/v1/areas', 10_000_000, 'areas.RequestBytes', 10_000_000),
]


# Known defect outside PR 28 (ApiGateway MapsGatewayFilter on codex/maps-production-integration): when
# a chunked body crosses the gateway limit after several buffers were already forwarded, the edge receives a
# cleanly terminated prefix and answers on it (here 400 for the unterminated JSON) before the gateway's 413.
# Kept strict: it is reported separately, and the run fails if it stops reproducing so this entry cannot go stale.
KNOWN_GATEWAY_DEFECTS = {('POST /api/v1/areas', 'signed-in-streamed-overflow')}


def ca_file():
    target = ROOT/'.tools/p28-e2e/caddy-root.pem'
    subprocess.run(['docker', 'cp', PROJECT+'-proxy-1:/data/caddy/pki/authorities/local/root.crt', str(target)], check=True,
                   capture_output=True, timeout=30)
    return str(target)


CA = ca_file()
TLS = ssl.create_default_context(cafile=CA)  # verification and hostname checks stay enabled


class Client:
    def __init__(self):
        self.cookies, self.csrf = {}, ''

    def _headers(self, extra):
        h = dict(extra)
        if self.cookies:
            h['Cookie'] = '; '.join(f'{k}={v}' for k, v in self.cookies.items())
        return h

    def _finish(self, conn):
        response = conn.getresponse()
        raw = response.read(1 << 20)
        for name, line in response.getheaders():
            if name.lower() == 'set-cookie':
                key, value = line.split(';', 1)[0].split('=', 1)
                if value:
                    self.cookies[key] = value
                else:
                    self.cookies.pop(key, None)
        try:
            body = json.loads(raw)
        except ValueError:
            body = {}
        if isinstance(body, dict) and isinstance(body.get('error'), dict):
            body = {**body, 'code': body['error'].get('code')}
        return response.status, body, response.getheader('X-Request-ID') or ''

    def json(self, method, path, value=None, mutation=False, headers=None):
        h = {'Origin': ORIGIN, 'X-CSRF-Token': self.csrf} if mutation else {}
        h.update(headers or {})
        data = None
        if value is not None:
            data = json.dumps(value).encode()
            h['Content-Type'] = 'application/json'
        conn = http.client.HTTPSConnection('localhost', PORT, context=TLS, timeout=30)
        try:
            conn.request(method, path, data, self._headers(h))
            return self._finish(conn)
        finally:
            conn.close()

    def body(self, method, path, size, declared, signed_in):
        """Send `size` bytes of an unterminated JSON string; declared=True sets Content-Length, else chunked.

        A streaming decoder cannot reject the prefix early, so it must read up to its byte limit.
        curl reads an early response while it is still uploading, so a refusal made from headers
        alone is observed rather than lost to a connection reset."""
        work = ROOT/'.tools/p28-e2e/requests'
        work.mkdir(mode=0o700, parents=True, exist_ok=True)
        payload, headers, response = work/'body', work/'headers', work/'response'
        with payload.open('wb') as f:
            head = b'{"name":"'
            f.write(head[:size])
            left = size - min(size, len(head))
            while left:
                n = min(left, 1 << 20)
                f.write(b'a' * n)
                left -= n
        h = {'Content-Type': 'application/json', 'Origin': ORIGIN, 'X-CSRF-Token': self.csrf}
        if signed_in and self.cookies:
            h['Cookie'] = '; '.join(f'{k}={v}' for k, v in self.cookies.items())
        if not declared:
            h['Transfer-Encoding'] = 'chunked'
        fd = os.open(headers, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, 'w') as f:
            # 'Expect:' disables curl's 100-continue so every case is a plain upload.
            f.write(''.join(f'{k}: {v}\n' for k, v in h.items()) + 'Expect:\n')
        try:
            out = subprocess.run(['curl', '--silent', '--show-error', '--http1.1', '--cacert', CA, '--max-time', '60',
                                  '--request', method, '--header', '@' + str(headers), '--data-binary', '@' + str(payload),
                                  '--dump-header', '-', '--output', str(response), '--write-out', '\n%{http_code}',
                                  ORIGIN + path], capture_output=True, text=True, timeout=90)
            lines = out.stdout.strip().splitlines()
            status = int(lines[-1]) if lines and lines[-1].isdigit() and lines[-1] != '000' else 'curl-exit-' + str(out.returncode)
            rid = next((l.split(':', 1)[1].strip() for l in lines if l.lower().startswith('x-request-id:')), '')
            try:
                body = json.loads(response.read_bytes())
            except (ValueError, OSError):
                body = {}
            if isinstance(body, dict) and isinstance(body.get('error'), dict):
                body = {**body, 'code': body['error'].get('code')}
            return status, body if isinstance(body, dict) else {}, rid
        finally:
            for path_ in (headers, payload, response):
                path_.unlink(missing_ok=True)

    def login(self):
        phone = '9000' + str(secrets.randbelow(1_000_000)).zfill(6)
        status, session, _ = self.json('GET', '/api/v1/maps-session/session')
        assert status == 200 and session.get('available') and not session.get('authenticated'), 'anonymous session expected'
        self.csrf = session['csrf']
        status, value, _ = self.json('POST', '/api/v1/maps-session/otp', {'phone_number': phone}, mutation=True)
        assert status == 200 and value.get('sent'), f'OTP request refused: {status}'
        otp = subprocess.run(['docker', 'exec', PROJECT+'-identity-cache-1', 'redis-cli', '--raw', 'GET', f'OTP:{phone}:LOGIN'],
                             capture_output=True, text=True, timeout=15).stdout.strip()
        assert re.fullmatch('[0-9]{6}', otp), 'synthetic OTP unavailable'
        status, value, _ = self.json('POST', '/api/v1/maps-session/login', {'phone_number': phone, 'otp': otp, 'device_info': 'PR 28 E2E',
                                                                             'os': 'local fixture', 'browser': 'e2e client'}, mutation=True)
        otp = ''
        assert status == 200 and value.get('signed_in'), f'sign-in refused: {status}'
        status, session, _ = self.json('GET', '/api/v1/maps-session/session')
        assert session.get('authenticated'), 'session not authenticated'
        self.csrf = session['csrf']
        return session['subject']


def provision(subject):
    """Approve the synthetic subject as an editor, as tests/e2e/maps-live does, in the owned database."""
    assert re.fullmatch('[0-9a-f-]{36}', subject), 'subject must be a UUID'
    sql = ''.join("INSERT INTO " + schema + ".actor_authorities(issuer,subject,role,approved) VALUES('https://identity.local/maps','"
                  + subject + "','editor',true) ON CONFLICT (issuer,subject) DO UPDATE SET role='editor',approved=true,active=true,"
                  "epoch=" + schema + ".actor_authorities.epoch+1;" for schema in ('spatial', 'routing'))
    subprocess.run(['docker', 'exec', '-i', PROJECT+'-database-1', 'psql', '-X', '-q', '-v', 'ON_ERROR_STOP=1', '-U', 'maps_bootstrap',
                    '-d', 'maps'], input=sql, text=True, check=True, capture_output=True, timeout=30)


def edge_events(since):
    out = subprocess.run(['docker', 'logs', '--since', since, PROJECT+'-edge-1'], capture_output=True, text=True, timeout=30)
    events = []
    for line in (out.stdout + out.stderr).splitlines():
        try:
            events.append(json.loads(line))
        except ValueError:
            pass
    return events


def main():
    report = {'origin': ORIGIN, 'project': PROJECT, 'cases': [], 'failures': []}
    started = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(time.time() - 2))
    client = Client()
    subject = client.login()
    report['subject_present'] = bool(subject)
    provision(subject)
    cases = []
    for method, path, limit, constant, gateway in ROUTES:
        cases.append((method, path, limit, constant, gateway, 'declared-overflow', limit + 1, True, True))
        cases.append((method, path, limit, constant, gateway, 'anonymous-exact-limit', limit, True, False))
        if limit > 0:
            cases.append((method, path, limit, constant, gateway, 'signed-in-exact-limit', limit, True, True))
            # limit+1 streamed: the gateway refuses it when its limit equals the edge's; otherwise the
            # edge must refuse it inside the domain handler after identity.
            cases.append((method, path, limit, constant, gateway, 'signed-in-streamed-overflow', limit + 1, False, True))
    for method, path, limit, constant, gateway, name, size, declared, signed_in in cases:
        status, body, rid = client.body(method, path, size, declared, signed_in)
        cases_row = {'route': f'{method} {path}', 'limit': limit, 'constant': constant, 'gateway_limit': gateway, 'case': name,
                     'status': status, 'code': body.get('code'), 'request_id': rid}
        report['cases'].append(cases_row)
        print(name, method, path, size, status, body.get('code'), flush=True)
    # A normal signed-in create and read through the same chain must still work.
    document = {'name': 'pr28-e2e', 'attributes': {}, 'geometry': {'type': 'Polygon', 'coordinates': [[[77, 12], [77.1, 12], [77.1, 12.1], [77, 12.1], [77, 12]]]}}
    status, created, rid = client.json('POST', '/api/v1/areas', document, mutation=True,
                                       headers={'Idempotency-Key': 'pr28-e2e-' + secrets.token_hex(8)})
    read_status = None
    if status == 200 and created.get('id'):
        read_status, read, _ = client.json('GET', '/api/v1/areas/' + created['id'])
        if read.get('document_json') and json.loads(read['document_json']) != document:
            read_status = 'document-mismatch'
    report['valid_create'] = {'status': status, 'request_id': rid, 'read_status': read_status}
    if status != 200 or read_status != 200:
        report['failures'].append({'case': 'valid-create', 'status': status, 'read_status': read_status})
    time.sleep(2)
    events = edge_events(started)
    by_request = {}
    for e in events:
        rid = e.get('request_id')
        if rid:
            by_request.setdefault(rid, []).append(e)
    for row in report['cases']:
        ev = by_request.get(row['request_id'], [])
        row['edge_resolve_events'] = sum(1 for e in ev if e.get('event') == 'maps_identity' and e.get('operation') == 'resolve')
        row['edge_status'] = next((e.get('status') for e in ev if 'status' in e and e.get('event') != 'maps_identity'), None)
        row['edge_java_validate_events'] = sum(1 for e in ev if e.get('event') == 'maps_identity' and e.get('operation') == 'validate')
        name, status, code = row['case'], row['status'], row['code']
        # Hop that answered: the edge sets X-Request-ID and logs it; the gateway's own refusal has neither.
        row['answered_by'] = 'edge' if row['request_id'] and ev else 'gateway' if not row['request_id'] else 'unknown'
        gateway_first = row['gateway_limit'] <= row['limit']
        problems = []
        if row['answered_by'] == 'unknown':
            problems.append('X-Request-ID present but no edge event')
        if name == 'declared-overflow':
            if status != 413 or code != 'PAYLOAD_TOO_LARGE':
                problems.append('declared overflow must be 413 PAYLOAD_TOO_LARGE')
            if row['answered_by'] != ('gateway' if gateway_first else 'edge'):
                problems.append('declared overflow answered by the wrong hop')
            if row['edge_resolve_events'] or row['edge_java_validate_events']:
                problems.append('declared overflow did identity work at the edge')
        if name == 'anonymous-exact-limit' and (status != 401 or row['answered_by'] != 'edge' or row['edge_java_validate_events']):
            problems.append('anonymous exact-limit must pass both admissions and get 401 at the edge without a Java call')
        if name == 'signed-in-exact-limit' and (status in (401, 413) or row['answered_by'] != 'edge' or row['edge_resolve_events'] != 1):
            problems.append('signed-in exact-limit must pass admission and one identity decision and reach the domain')
        if name == 'signed-in-streamed-overflow':
            if status != 413 or code != 'PAYLOAD_TOO_LARGE':
                problems.append('streamed overflow must be 413 PAYLOAD_TOO_LARGE')
            if gateway_first and row['answered_by'] != 'gateway':
                problems.append('gateway must refuse streamed overflow at its equal limit')
            if not gateway_first and (row['answered_by'] != 'edge' or row['edge_resolve_events'] != 1):
                problems.append('edge domain must refuse streamed overflow after one identity decision')
        row['problems'] = problems
        known = (row['route'], name) in KNOWN_GATEWAY_DEFECTS
        if known:
            row['known_gateway_defect'] = True
            (report.setdefault('known_gateway_defects', []) if problems else report['failures']).append(
                row if problems else {**row, 'problems': ['known gateway defect no longer reproduces; remove the entry']})
        elif problems:
            report['failures'].append(row)
    report['passed'] = not report['failures']
    out = ROOT/'.tools/p28-e2e/e2e-report.json'
    out.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'passed': report['passed'], 'cases': len(report['cases']), 'failures': len(report['failures']), 'report': str(out)}))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
