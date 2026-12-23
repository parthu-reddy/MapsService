"""The VM side of load_users.py (P14-T005 Phase 2). Runs as root on the Oracle VM's host python3 (Ubuntu 22.04,
Python 3.10: standard library only, no 3.11+ syntax). load_users.py uploads it and runs

    python3 load_users_vm.py <sign-in|approve|smoke|cleanup> <base64 JSON config> [--fresh]

Every command prints exactly one JSON line on stdout. That line never holds a phone number, OTP, cookie, CSRF token,
DSN password or raw subject: subjects appear only as subject_hash() and `emit` refuses to print a known secret
(`secret_in_output`). Session secrets live only in the state folder (0700) as sessions.json (0600), which Phase 3's
generator reads; subjects.json is the registry of load-user subjects that approve and cleanup accept.

Load users are the seeded Dev customers of the Food Delivery DummyData generator
(Deployment/OracleDeployment/DummyData/generate_users_dummy_data.py: customer i has phone 800000 + i zero-padded to 4).
The user approved signing them in through the Dev OTP lookup on 14 Dec 2026; their Maps writes are removed afterwards.
"""
import base64
import hashlib
import http.client
import json
import os
import re
import secrets
import socket
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

UUID = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$')
DEVICE = 'maps-p14-t005-load'
# Re-sign-in (or refresh idle) this long before the session's reported expiry. The edge reports the earlier of the
# 15-minute absolute expiry and 5 minutes after the last activity, so a margin under 5 minutes always acts before either.
RESIGN_MARGIN_S = 120
# The gateway allows 30 sign-in requests per client per hour and each sign-in spends 2 (otp, login). Keep 2 in reserve.
SIGN_IN_BUDGET = 14
SIGN_IN_WINDOW_S = 3600
OTP_LOOKUP_TRIES = 6

# Cleanup, children before parents. Every table that references spatial.resource_authorities through foreign keys,
# directly or through another such table (fk_closure()), must be listed: cleanup refuses on any difference. Each
# predicate selects the doomed rows through the temporary tables doomed (resource ids) and doomed_events (their events).
CLEANUP_STEPS = (
    ('spatial.mutation_receipts', 'event_id IN (SELECT id FROM doomed_events)'),
    ('spatial.mutation_outbox', 'event_id IN (SELECT id FROM doomed_events) OR resource_id IN (SELECT id FROM doomed)'),
    ('spatial.resource_invalidations', 'event_id IN (SELECT id FROM doomed_events) OR resource_id IN (SELECT id FROM doomed)'),
    ('spatial.permission_events', 'id IN (SELECT id FROM doomed_events)'),
    ('spatial.resource_grants', 'resource_id IN (SELECT id FROM doomed)'),
    ('spatial.metadata_record_revisions', 'object_id IN (SELECT id FROM doomed)'),
    ('spatial.metadata_template_revisions', 'object_id IN (SELECT id FROM doomed)'),
    ('spatial.metadata_objects', 'id IN (SELECT id FROM doomed)'),
    ('spatial.area_publication_reviews', 'area_id IN (SELECT id FROM doomed)'),
    ('spatial.area_repair_consents', 'area_id IN (SELECT id FROM doomed)'),
    ('spatial.area_revisions', 'area_id IN (SELECT id FROM doomed)'),
    ('spatial.area_records', 'id IN (SELECT id FROM doomed)'),
    ('spatial.delivery_jobs', 'resource_id IN (SELECT id FROM doomed)'),
    ('spatial.saved_places', 'id IN (SELECT id FROM doomed)'),
    ('spatial.resource_authorities', 'id IN (SELECT id FROM doomed)'),
)
FK_CLOSURE_SQL = """WITH RECURSIVE ref(tbl) AS (
 SELECT 'spatial.resource_authorities'::regclass
 UNION SELECT c.conrelid::regclass FROM pg_constraint c JOIN ref ON c.confrelid = ref.tbl WHERE c.contype = 'f')
SELECT tbl::text FROM ref ORDER BY 1;
"""


class Failure(Exception):
    """A finite, printable failure kind; never carries a value from a request or response."""
    def __init__(self, kind):
        super().__init__(kind)
        self.kind = kind


def phone(index):
    """The DummyData generator's phone for customer `index` (1..500)."""
    if not isinstance(index, int) or not 1 <= index <= 500:
        raise Failure('not_a_seeded_customer')
    return '800000%04d' % index


def subject_hash(issuer, subject):
    return hashlib.sha256((issuer + '\x00' + subject).encode()).hexdigest()[:16]


def sign_in_due(expires_at, now, margin=RESIGN_MARGIN_S):
    """True when a session that the edge says expires at `expires_at` (epoch seconds) must be renewed at `now`."""
    return now >= expires_at - margin


def parse_rfc3339(text):
    """Epoch seconds of the edge's RFC 3339 (nanosecond, Z) expires_at; Python 3.10 fromisoformat cannot read it."""
    match = re.fullmatch(r'(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,9}))?Z', text or '')
    if not match:
        raise Failure('expires_at_invalid')
    y, mo, d, h, mi, s, frac = match.groups()
    import calendar
    return calendar.timegm((int(y), int(mo), int(d), int(h), int(mi), int(s))) + (int(frac.ljust(9, '0')) / 1e9 if frac else 0)


def sign_ins_allowed(history, now, wanted):
    """history: epoch seconds of earlier sign-ins from this client. True when `wanted` more stay inside the budget."""
    recent = [t for t in history if now - t < SIGN_IN_WINDOW_S]
    return len(recent) + wanted <= SIGN_IN_BUDGET


def emit(payload, forbidden):
    """Print payload as one JSON line, refusing if any forbidden value (phone, OTP, cookie, CSRF, subject) is in it."""
    text = json.dumps(payload, sort_keys=True)
    if any(value and value in text for value in forbidden):
        text = json.dumps(dict(error_kind='secret_in_output'))
    print(text, flush=True)
    return text


# ------------------------------------------------------------------ HTTP
class Cookies:
    def __init__(self, values=None):
        self.values = dict(values or {})

    def take(self, headers):
        for name, value in headers:
            if name.lower() != 'set-cookie':
                continue
            parts = [p.strip() for p in value.split(';')]
            key, _, val = parts[0].partition('=')
            gone = not val or any(p.lower().startswith('max-age=') and int(p.split('=', 1)[1]) <= 0 for p in parts[1:])
            if gone:
                self.values.pop(key, None)
            else:
                self.values[key] = val

    def header(self):
        return '; '.join(f'{k}={v}' for k, v in sorted(self.values.items()))


class Edge:
    """HTTPS to Caddy with the public hostname, and the Dev OTP lookup on labouffe.in. config['connect'] is where Caddy is
    reached: the VM's loopback (load_users.py) or the proxy service name from a generator shard on the ingress network
    (p14_keeper.py), so each shard signs in as its own gateway client (D5). Tests replace maps() and dev_otp()."""
    def __init__(self, config):
        self.host, self.origin, self.dev, self.connect = config['host'], config['origin'], config['dev_otp_base'], config['connect']
        self.context = ssl.create_default_context(cafile=config['ca_file'])
        self.context.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN

    def maps(self, method, path, cookies, headers=None, body=None):
        connection = http.client.HTTPSConnection(self.host, timeout=20)
        connection.sock = self.context.wrap_socket(socket.create_connection((self.connect, 443), timeout=20), server_hostname=self.host)
        sent = {'Host': self.host, 'Accept': 'application/json', 'User-Agent': 'maps-p14-t005-load-users/1', **(headers or {})}
        if cookies.values:
            sent['Cookie'] = cookies.header()
        data = None if body is None else (body if isinstance(body, bytes) else json.dumps(body, separators=(',', ':')).encode())
        if data is not None:
            sent.setdefault('Content-Type', 'application/json')
        try:
            connection.request(method, path, data, sent)
            response = connection.getresponse()
            raw = response.read(2_000_000)
            got = response.getheaders()
        except (OSError, http.client.HTTPException):
            raise Failure('maps_unreachable')
        finally:
            connection.close()
        cookies.take(got)
        return response.status, {k.lower(): v for k, v in got}, raw

    def dev_otp(self, number):
        url = self.dev + '/api/v1/auth/dev/otp?' + urllib.parse.urlencode(dict(phoneNumber=number, purpose='LOGIN'))
        request = urllib.request.Request(url, headers={'Accept': 'application/json', 'User-Agent': 'maps-p14-t005-load-users/1'})
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                return response.status, response.read(65536)
        except urllib.error.HTTPError as failure:
            return failure.code, b''
        except (OSError, ValueError):
            raise Failure('dev_otp_unreachable')


def json_body(raw):
    try:
        return json.loads(raw)
    except ValueError:
        return None


# ------------------------------------------------------------------ sign-in
class Session:
    def __init__(self, user, cookies, csrf='', subject='', expires_at=0.0):
        self.user, self.cookies, self.csrf, self.subject, self.expires_at = user, cookies, csrf, subject, expires_at

    def stored(self):
        return dict(user=self.user, cookies=self.cookies.values, csrf=self.csrf, subject=self.subject, expires_at=self.expires_at)


def current(edge, session):
    """GET /session with this session's cookies: (authenticated, subject, csrf, expires_at epoch)."""
    status, _, raw = edge.maps('GET', '/api/v1/maps-session/session', session.cookies)
    view = json_body(raw) if status == 200 else None
    if not isinstance(view, dict) or view.get('available') is not True:
        raise Failure('session_status_%d' % status)
    if not view.get('authenticated'):
        return False, '', view.get('csrf') or '', 0.0
    return True, view.get('subject') or '', view.get('csrf') or '', parse_rfc3339(view.get('expires_at'))


def sign_in(edge, config, user, steps):
    """The browser's Maps sign-in for one load user. steps gets (step, status) pairs only."""
    session = Session(user, Cookies())
    authenticated, _, nonce, _ = current(edge, session)
    steps.append(('bind', 200))
    if authenticated or len(nonce) != 43:
        raise Failure('bind_unexpected')
    number = phone(user)
    mutation = {'Origin': config['origin'], 'X-CSRF-Token': nonce}
    status, _, raw = edge.maps('POST', '/api/v1/maps-session/otp', session.cookies, mutation, {'phone_number': number})
    steps.append(('otp', status))
    if status != 200 or (json_body(raw) or {}).get('sent') is not True:
        raise Failure('otp_refused_%d' % status)
    code = ''
    for attempt in range(OTP_LOOKUP_TRIES):
        status, raw = edge.dev_otp(number)
        body = json_body(raw) if status == 200 else None
        code = body.get('data') if isinstance(body, dict) else None
        if isinstance(code, str) and re.fullmatch(r'\d{6}', code):
            break
        code = ''
        time.sleep(1)
    steps.append(('dev_otp', status))
    if not code:
        raise Failure('dev_otp_missing_%d' % status)
    login = {'phone_number': number, 'otp': code, 'device_info': DEVICE, 'os': 'linux', 'browser': 'load_users'}
    status, _, raw = edge.maps('POST', '/api/v1/maps-session/login', session.cookies, mutation, login)
    steps.append(('login', status))
    body = json_body(raw) or {}
    if status == 409 and body.get('code') == 'SESSION_LIMIT':
        # Replace only a session this tool made earlier (same device label); never sign a person out.
        ours = [s.get('id') for s in body.get('sessions') or [] if isinstance(s, dict) and s.get('device') == DEVICE and UUID.match(str(s.get('id')))]
        if not ours:
            raise Failure('session_limit_foreign')
        status, _, raw = edge.maps('POST', '/api/v1/maps-session/login', session.cookies, mutation, dict(login, replace_session_id=ours[0]))
        steps.append(('login_replace', status))
        body = json_body(raw) or {}
    del code, login
    if status != 200 or body.get('signed_in') is not True:
        raise Failure('login_refused_%d' % status)
    authenticated, subject, csrf, expires_at = current(edge, session)
    steps.append(('session', 200))
    if not authenticated or not UUID.match(subject) or len(csrf) != 43:
        raise Failure('session_not_authenticated')
    session.subject, session.csrf, session.expires_at = subject, csrf, expires_at
    return session


def keep(edge, config, stored, now):
    """A stored session that is still valid for longer than the margin, refreshing its idle clock once if needed;
    None when a full sign-in is due."""
    session = Session(stored['user'], Cookies(stored['cookies']), stored['csrf'], stored['subject'], stored['expires_at'])
    authenticated, subject, csrf, expires_at = current(edge, session)
    if not authenticated or subject != session.subject:
        return None
    session.csrf, session.expires_at = csrf, expires_at
    if sign_in_due(expires_at, now):
        status, _, _ = edge.maps('POST', '/api/v1/maps-session/activity', session.cookies,
                                 {'Origin': config['origin'], 'X-CSRF-Token': csrf})
        if status != 200:
            return None
        authenticated, subject, csrf, expires_at = current(edge, session)
        if not authenticated or subject != session.subject or sign_in_due(expires_at, now):
            return None
        session.csrf, session.expires_at = csrf, expires_at
    return session


class State:
    """sessions.json (secrets), subjects.json (registry) and sign-ins.json (budget history) in a 0700 folder."""
    def __init__(self, folder):
        self.folder = folder
        os.makedirs(folder, mode=0o700, exist_ok=True)
        os.chmod(folder, 0o700)

    def read(self, name, default):
        try:
            with open(os.path.join(self.folder, name)) as file:
                return json.load(file)
        except FileNotFoundError:
            return default

    def write(self, name, value):
        path = os.path.join(self.folder, name)
        descriptor = os.open(path + '.tmp', os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(descriptor, 'w') as file:
            json.dump(value, file)
        os.replace(path + '.tmp', path)


def sign_in_all(edge, config, state, fresh=False, now=time.time):
    """Reuse or renew a session for every configured user. Returns (sessions by user, report rows)."""
    stored = {int(k): v for k, v in state.read('sessions.json', {}).items()}
    registry = {int(k): v for k, v in state.read('subjects.json', {}).items()}
    history = state.read('sign-ins.json', [])
    sessions, rows = {}, []
    for user in config['users']:
        steps, started = [], time.monotonic()
        session = None if fresh or user not in stored else keep(edge, config, stored[user], now())
        reused = session is not None
        if not reused:
            if not sign_ins_allowed(history, now(), 1):
                raise Failure('sign_in_budget')
            history.append(now())
            state.write('sign-ins.json', [t for t in history if now() - t < SIGN_IN_WINDOW_S])
            session = sign_in(edge, config, user, steps)
        if registry.get(user, session.subject) != session.subject:
            raise Failure('subject_changed')
        registry[user] = session.subject
        sessions[user] = session
        stored[user] = session.stored()
        state.write('sessions.json', {str(k): v for k, v in stored.items()})
        state.write('subjects.json', {str(k): v for k, v in registry.items()})
        rows.append(dict(user=user, subject_hash=subject_hash(config['issuer'], session.subject), reused=reused,
                         expires_in_s=round(session.expires_at - now()), steps=steps,
                         elapsed_ms=round((time.monotonic() - started) * 1000)))
    return sessions, rows


# ------------------------------------------------------------------ database (owner role, on the VM)
def psql(config, sql):
    command = config['compose'] + ' exec -T database psql -X -q -At -v ON_ERROR_STOP=1 -U maps_bootstrap -d maps'
    done = subprocess.run(['bash', '-c', command], input=sql.encode(), capture_output=True, timeout=120)
    if done.returncode:
        raise Failure('psql_failed')
    return done.stdout.decode()


def literal(value):
    """A SQL string literal for an issuer or a canonical UUID subject only."""
    if not (UUID.match(value) or re.fullmatch(r'https://[a-z0-9.-]+(/[a-z0-9/_-]*)?', value)):
        raise Failure('literal_refused')
    return "'" + value + "'"


def approve_sql(issuer, subjects):
    values = ','.join(f"({literal(issuer)},{literal(s)},'editor',true,true)" for s in subjects)
    listed = ','.join(literal(s) for s in subjects)
    return (f'INSERT INTO spatial.actor_authorities(issuer,subject,role,approved,active) VALUES {values} '
            'ON CONFLICT (issuer,subject) DO NOTHING;\n'
            f"SELECT subject||' '||role||' '||approved::text||' '||active::text FROM spatial.actor_authorities "
            f'WHERE issuer={literal(issuer)} AND subject IN ({listed}) ORDER BY subject;\n')


def load_subjects(state, requested=None):
    """The registry's subjects; `requested` (raw subjects) must all be load users, or nothing runs."""
    registry = sorted(set(state.read('subjects.json', {}).values()))
    if requested is None:
        return registry
    foreign = [s for s in requested if s not in registry]
    if foreign:
        raise Failure('not_a_load_user')
    return sorted(set(requested))


def cleanup_sql(issuer, subjects):
    """One transaction deleting every row of the load users' resources, children first, then the remaining counts.
    Every predicate is bound to resources owned by exactly these subjects under exactly this issuer."""
    listed = ','.join(literal(s) for s in subjects)
    lines = ['BEGIN;',
             'CREATE TEMP TABLE doomed ON COMMIT PRESERVE ROWS AS SELECT id FROM spatial.resource_authorities '
             f'WHERE owner_issuer={literal(issuer)} AND owner_subject IN ({listed});',
             'CREATE TEMP TABLE doomed_events AS SELECT id FROM spatial.permission_events WHERE resource_id IN (SELECT id FROM doomed);']
    lines += [f'DELETE FROM {table} WHERE {predicate};' for table, predicate in CLEANUP_STEPS]
    lines.append('COMMIT;')
    lines += [f"SELECT 'remaining {table} '||count(*) FROM {table} WHERE {predicate};" for table, predicate in CLEANUP_STEPS]
    lines.append(f"SELECT 'remaining owned '||count(*) FROM spatial.resource_authorities WHERE owner_issuer={literal(issuer)} "
                 f'AND owner_subject IN ({listed});')
    lines.append("SELECT 'deleted '||count(*) FROM doomed;")
    return '\n'.join(lines) + '\n'


def parse_cleanup(text):
    remaining, deleted = {}, None
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[0] == 'remaining':
            remaining[parts[1]] = int(parts[2])
        elif len(parts) == 2 and parts[0] == 'deleted':
            deleted = int(parts[1])
    return remaining, deleted


def cleanup(config, state, requested=None):
    subjects = load_subjects(state, requested)
    closure = sorted(psql(config, FK_CLOSURE_SQL).split())
    listed = sorted(table for table, _ in CLEANUP_STEPS)
    if closure != listed:
        return dict(ok=False, error_kind='schema_drift', missing=sorted(set(closure) - set(listed)), extra=sorted(set(listed) - set(closure)))
    if not subjects:
        return dict(ok=True, subjects=0, deleted=0, remaining={})
    remaining, deleted = parse_cleanup(psql(config, cleanup_sql(config['issuer'], subjects)))
    expected = {table for table, _ in CLEANUP_STEPS} | {'owned'}
    ok = set(remaining) == expected and all(n == 0 for n in remaining.values()) and deleted is not None
    return dict(ok=ok, subjects=len(subjects), deleted=deleted, remaining=remaining)


def approve(config, state):
    subjects = load_subjects(state)
    if not subjects:
        raise Failure('no_load_users_signed_in')
    rows = [line.split() for line in psql(config, approve_sql(config['issuer'], subjects)).splitlines() if line.strip()]
    good = {r[0] for r in rows if len(r) == 4 and r[1:] == ['editor', 'true', 'true']}
    return dict(ok=good == set(subjects), approved=len(good), conflicts=len(subjects) - len(good),
                subjects=[subject_hash(config['issuer'], s) for s in subjects])


# ------------------------------------------------------------------ smoke
def square(lon, lat, size=0.002):
    ring = [[lon, lat], [lon + size, lat], [lon + size, lat + size], [lon, lat + size], [lon, lat]]
    return {'type': 'Polygon', 'coordinates': [[[round(x, 6), round(y, 6)] for x, y in ring]]}


def key():
    return 'p14-' + secrets.token_hex(16)


def smoke_user(edge, config, session, slot):
    """One create/read/update/note/relations round for one user. Returns (checks, bodies)."""
    write = lambda k, extra=None: {'Origin': config['origin'], 'X-CSRF-Token': session.csrf, 'Idempotency-Key': k, **(extra or {})}  # noqa: E731
    checks, bodies = {}, dict(areas=[], metadata=[], relations=[])
    lon, lat = round(77.50 + 0.01 * slot, 6), 12.95
    tag = subject_hash(config['issuer'], session.subject)

    def create(name, geometry):
        k = key()
        status, headers, raw = edge.maps('POST', '/api/v1/areas', session.cookies, write(k),
                                         {'name': name, 'attributes': {'purpose': 'p14-t005-smoke'}, 'geometry': geometry})
        body = json_body(raw) if status == 200 else None
        ok = isinstance(body, dict) and bool(UUID.match(str(body.get('id')))) and body.get('revision') == 1 \
            and body.get('committed_revision') == 1 and body.get('operation_key') == k and body.get('lifecycle') == 'active' \
            and headers.get('etag') == body.get('etag') == '"area:%s:1"' % body.get('id')
        if body is not None:
            bodies['areas'].append(body)
        return ok, status, body or {}

    checks['create_a'], status_a, a = create(f'P14 load {tag} A', square(lon, lat))
    checks['create_b'], status_b, b = create(f'P14 load {tag} B', square(lon + 0.002, lat))
    statuses = dict(create_a=status_a, create_b=status_b)
    if not (checks['create_a'] and checks['create_b']):
        return checks, bodies, statuses
    status, headers, raw = edge.maps('GET', '/api/v1/areas/' + a['id'], session.cookies)
    read = json_body(raw) if status == 200 else None
    statuses['read_a'] = status
    checks['read_a'] = isinstance(read, dict) and read.get('id') == a['id'] and read.get('revision') == 1 \
        and headers.get('etag') == a['etag'] and read.get('document_sha256') == a['document_sha256']
    if read is not None:
        bodies['areas'].append(read)
    k = key()
    status, headers, raw = edge.maps('PUT', '/api/v1/areas/' + a['id'], session.cookies, write(k, {'If-Match': a['etag']}),
                                     {'name': f'P14 load {tag} A updated', 'attributes': {'purpose': 'p14-t005-smoke'}, 'geometry': square(lon, lat)})
    updated = json_body(raw) if status == 200 else None
    statuses['update_a'] = status
    checks['update_a'] = isinstance(updated, dict) and updated.get('id') == a['id'] and updated.get('revision') == 2 \
        and updated.get('committed_revision') == 2 and headers.get('etag') == updated.get('etag') == '"area:%s:2"' % a['id'] \
        and json.loads(updated.get('document_json') or '{}').get('name') == f'P14 load {tag} A updated'
    if updated is not None:
        bodies['areas'].append(updated)
    record = {'schema_version': 1, 'subject_kind': 'custom_area', 'subject_id': a['id'], 'subject_revision': '2',
              'attributes': {'note': 'P14-T005 load smoke'}}
    status, headers, raw = edge.maps('POST', '/api/v1/metadata/records', session.cookies, write(key()), record)
    receipt = json_body(raw) if status == 200 else None
    statuses['note'] = status
    note_id = (receipt or {}).get('resource_id', '')
    checks['note'] = isinstance(receipt, dict) and bool(UUID.match(str(note_id))) and receipt.get('revision') == 1 \
        and headers.get('etag') == '"metadata:%s:1"' % note_id
    if checks['note']:
        status, headers, raw = edge.maps('GET', '/api/v1/metadata/records/' + note_id, session.cookies)
        snapshot = json_body(raw) if status == 200 else None
        statuses['read_note'] = status
        document = json.loads((snapshot or {}).get('document_json') or '{}')
        checks['read_note'] = isinstance(snapshot, dict) and snapshot.get('id') == note_id and snapshot.get('revision') == 1 \
            and document.get('subject_id') == a['id'] and document.get('subject_revision') == '2' \
            and document.get('attributes') == {'note': 'P14-T005 load smoke'}
        if snapshot is not None:
            bodies['metadata'].append(snapshot)
    analysis = {'crs': 'EPSG:4326', 'private_selection': {'target': {'id': a['id'], 'revision': 2},
                                                          'candidates': [{'id': b['id'], 'revision': 1}]}, 'limit': 16}
    status, _, raw = edge.maps('POST', '/api/v1/spatial/relations', session.cookies,
                               {'Origin': config['origin'], 'X-CSRF-Token': session.csrf}, analysis)
    page = json_body(raw) if status == 200 else None
    statuses['relations'] = status
    results = (page or {}).get('results') or []
    checks['relations'] = isinstance(page, dict) and page.get('total_count') == 1 and len(results) == 1 \
        and results[0].get('id') == b['id'] and results[0].get('relation') == 'EDGE_NEIGHBOUR'
    if page is not None:
        bodies['relations'].append(dict(value=page, candidates=[b['id']]))
    return checks, bodies, statuses


def scrub(value, hidden):
    """value with every string equal to a hidden value (a raw subject in an author field) replaced."""
    if isinstance(value, dict):
        return {k: scrub(v, hidden) for k, v in value.items()}
    if isinstance(value, list):
        return [scrub(v, hidden) for v in value]
    return '[REDACTED]' if isinstance(value, str) and value in hidden else value


def smoke(edge, config, state):
    sessions, rows = sign_in_all(edge, config, state)
    users, bodies = [], dict(areas=[], metadata=[], relations=[])
    try:
        for slot, user in enumerate(config['users']):
            started = time.monotonic()
            checks, found, statuses = smoke_user(edge, config, sessions[user], slot)
            for kind in bodies:
                bodies[kind] += found[kind]
            users.append(dict(user=user, subject_hash=subject_hash(config['issuer'], sessions[user].subject), checks=checks,
                              statuses=statuses, elapsed_ms=round((time.monotonic() - started) * 1000)))
    finally:
        removed = cleanup(config, state)
    bodies = scrub(bodies, {s.subject for s in sessions.values()})
    return dict(sign_in=rows, users=users, bodies=bodies, cleanup=removed), sessions


# ------------------------------------------------------------------ entry
def forbidden(config, state):
    """Every value that must never reach stdout: phones, and each stored cookie, CSRF and subject."""
    values = [phone(u) for u in config['users']]
    for stored in state.read('sessions.json', {}).values():
        values += list(stored.get('cookies', {}).values()) + [stored.get('csrf', ''), stored.get('subject', '')]
    return [v for v in values if v]


def main(argv, edge_factory=Edge):
    command, config = argv[0], json.loads(base64.b64decode(argv[1]))
    state = State(config['state_dir'])
    started = time.monotonic()
    payload = dict(command=command)
    try:
        edge = edge_factory(config)
        if command == 'sign-in':
            _, payload['sign_in'] = sign_in_all(edge, config, state, fresh='--fresh' in argv[2:])
        elif command == 'approve':
            payload['approve'] = approve(config, state)
            if not payload['approve']['ok']:
                raise Failure('actor_conflict')
        elif command == 'smoke':
            result, _ = smoke(edge, config, state)
            payload.update(result)
        elif command == 'cleanup':
            payload['cleanup'] = cleanup(config, state)
            if not payload['cleanup']['ok']:
                raise Failure(payload['cleanup'].get('error_kind') or 'cleanup_incomplete')
        else:
            raise Failure('unknown_command')
        payload['error_kind'] = None
    except Failure as failure:
        payload['error_kind'] = failure.kind
    except Exception as failure:  # a finite class name only, never the message
        payload['error_kind'] = 'unexpected_' + type(failure).__name__
    payload['elapsed_ms'] = round((time.monotonic() - started) * 1000)
    emit(payload, forbidden(config, state))
    return 0 if payload['error_kind'] is None else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
