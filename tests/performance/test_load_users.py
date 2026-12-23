"""P14-T005 Phase 2 load users (scripts/performance/load_users.py and load_users_vm.py): only seeded Dev customers, the
browser's sign-in sequence, re-sign-in before expiry, cleanup bound to the load users' resources, and no phone number,
OTP, cookie, CSRF token or raw subject in anything printed or kept."""
import base64
import contextlib
import hashlib
import importlib.util
import io
import json
import re
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/performance'))
sys.path.insert(0, str(ROOT/'scripts/deploy'))
spec = importlib.util.spec_from_file_location('load_users_vm', ROOT/'scripts/performance/load_users_vm.py')
vm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vm)
sys.modules['load_users_vm'] = vm
spec = importlib.util.spec_from_file_location('load_users', ROOT/'scripts/performance/load_users.py')
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)

ISSUER = 'https://labouffe.in/identity/maps'
ORIGIN = 'https://maps.labouffe.in'
OTP = '418263'
SUBJECTS = {u: str(uuid.UUID(int=u, version=4)) for u in range(1, 501)}


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def area_view(area_id, revision, document):
    raw = json.dumps(document, separators=(',', ':'))
    summary = dict(shape_sha256='sha256:' + 'a' * 64, coverage_snapshot='sha256:' + 'b' * 64, source_release='r', coverage_release='c',
                   policy='p', area_m2=40000.0, perimeter_m=800.0, parts=1, holes=0, vertices=4)
    return dict(id=area_id, revision=revision, lifecycle='active', etag=f'"area:{area_id}:{revision}"', document_json=raw,
                document_sha256=sha(raw), metadata_json=json.dumps(dict(attributes=document['attributes'])), summary=summary)


class FakeEdge:
    """The edge's Maps session lifecycle and the signed-in routes, as the Go handlers answer them. Cookie values, CSRF
    tokens and subjects are distinctive so a leak is findable in any output."""
    def __init__(self, config, session_limit=None, relation='EDGE_NEIGHBOUR', area_status=200):
        self.config, self.session_limit, self.relation, self.area_status = config, session_limit, relation, area_status
        self.sessions, self.otps, self.calls, self.areas, self.notes = {}, {}, [], {}, {}
        self.counter = 0

    def token(self, kind):
        self.counter += 1
        return (kind + str(self.counter) + 'X' * 43)[:43]

    def mutation_ok(self, headers, csrf):
        return headers.get('Origin') == ORIGIN and headers.get('X-CSRF-Token') == csrf

    def reply(self, status, body, cookies=()):
        return status, {'etag': body.pop('_etag', None)} if isinstance(body, dict) and '_etag' in body else {}, \
            json.dumps(body).encode(), cookies

    def maps(self, method, path, cookies, headers=None, body=None):
        headers = headers or {}
        self.calls.append((method, path, dict(headers)))
        status, out_headers, raw, set_cookies = self.route(method, path, cookies, headers, body)
        cookies.take(list(set_cookies))
        return status, out_headers, raw

    def session_of(self, cookies):
        return self.sessions.get(cookies.values.get('__Host-maps-load'))

    def route(self, method, path, cookies, headers, body):
        session = self.session_of(cookies)
        if path == '/api/v1/maps-session/session':
            if session:
                return self.reply(200, dict(available=True, authenticated=True, subject=session['subject'], csrf=session['csrf'],
                                            expires_at=session['expires_at'], authority=ISSUER, mfa=False))
            nonce = cookies.values.get('__Host-maps-login-load') or self.token('nonce')
            return self.reply(200, dict(available=True, authenticated=False, csrf=nonce, mfa=False),
                              [('Set-Cookie', f'__Host-maps-login-load={nonce}; Path=/; Max-Age=300; HttpOnly; Secure')])
        if path in ('/api/v1/maps-session/otp', '/api/v1/maps-session/login'):
            nonce = cookies.values.get('__Host-maps-login-load')
            if not nonce or not self.mutation_ok(headers, nonce):
                return self.reply(403, dict(code='FORBIDDEN'))
            number = body['phone_number']
            if path.endswith('/otp'):
                self.otps[number] = OTP
                return self.reply(200, dict(sent=True))
            if body.get('otp') != self.otps.get(number):
                return self.reply(401, dict(code='SIGN_IN_REQUIRED'))
            if self.session_limit and 'replace_session_id' not in body:
                return self.reply(409, dict(code='SESSION_LIMIT', sessions=self.session_limit))
            user = int(number[-4:])
            cookie = self.token('cookie')
            self.sessions[cookie] = dict(subject=SUBJECTS[user], csrf=self.token('csrf'), expires_at='2099-01-01T00:00:00.123456789Z')
            self.replaced = body.get('replace_session_id')
            return self.reply(200, dict(signed_in=True), [('Set-Cookie', f'__Host-maps-load={cookie}; Path=/; Max-Age=900'),
                                                         ('Set-Cookie', '__Host-maps-login-load=; Path=/; Max-Age=0')])
        if not session:
            return self.reply(401, dict(code='SIGN_IN_REQUIRED'))
        if path == '/api/v1/maps-session/activity':
            return self.reply(200 if self.mutation_ok(headers, session['csrf']) else 403, dict(active=True))
        if method in ('POST', 'PUT') and not self.mutation_ok(headers, session['csrf']):
            return self.reply(403, dict(code='FORBIDDEN'))
        if path == '/api/v1/areas' and method == 'POST':
            area_id = str(uuid.uuid4())
            self.areas[area_id] = (1, body)
            view = area_view(area_id, 1, body)
            return self.reply(self.area_status, dict(view, committed_revision=1, operation_key=headers['Idempotency-Key'], _etag=view['etag']))
        if path.startswith('/api/v1/areas/'):
            area_id = path.rsplit('/', 1)[1]
            revision, document = self.areas[area_id]
            if method == 'PUT':
                if headers.get('If-Match') != f'"area:{area_id}:{revision}"':
                    return self.reply(412, dict(code='PRECONDITION_FAILED'))
                revision, document = revision + 1, body
                self.areas[area_id] = (revision, document)
                view = area_view(area_id, revision, document)
                return self.reply(200, dict(view, committed_revision=revision, operation_key=headers['Idempotency-Key'], _etag=view['etag']))
            view = area_view(area_id, revision, document)
            return self.reply(200, dict(view, _etag=view['etag']))
        if path == '/api/v1/metadata/records':
            note = str(uuid.uuid4())
            self.notes[note] = body
            return self.reply(200, dict(event_id=str(uuid.uuid4()), resource_id=note, revision=1, epoch=1, _etag=f'"metadata:{note}:1"'))
        if path.startswith('/api/v1/metadata/records/'):
            note = path.rsplit('/', 1)[1]
            raw = json.dumps(self.notes[note], separators=(',', ':'))
            return self.reply(200, dict(id=note, revision=1, etag=f'"metadata:{note}:1"', lifecycle='draft', document_json=raw,
                                        document_sha256=sha(raw), author=session['subject']))
        if path == '/api/v1/spatial/relations':
            candidate = body['private_selection']['candidates'][0]['id']
            return self.reply(200, dict(crs='EPSG:4326', algorithm_version='postal-exact-wgs84-v1', analysis_sha256='c' * 64, total_count=1,
                                        returned_count=1, next_cursor=None,
                                        results=[dict(id=candidate, relation=self.relation, shared_border_m=217.0, distance_m=0.0,
                                                      de9im='FF2F11212', within_3m_diagnostic=False)]))
        return self.reply(404, dict(code='NOT_FOUND'))

    def dev_otp(self, number):
        return 200, json.dumps(dict(success=True, data=self.otps.get(number))).encode()


class FakeDatabase:
    """psql on the VM: answers the closure query with the real staging set and records the statements."""
    def __init__(self, closure=None, actor_rows=None, remaining=0):
        self.closure = closure if closure is not None else sorted(t for t, _ in vm.CLEANUP_STEPS)
        self.actor_rows, self.remaining, self.statements = actor_rows, remaining, []

    def __call__(self, config, sql):
        self.statements.append(sql)
        if sql == vm.FK_CLOSURE_SQL:
            return '\n'.join(self.closure) + '\n'
        if sql.startswith('INSERT INTO spatial.actor_authorities'):
            subjects = re.findall(r"\('https://[^']+','([0-9a-f-]{36})'", sql)
            return '\n'.join(self.actor_rows or [f'{s} editor true true' for s in subjects]) + '\n'
        if sql.startswith('BEGIN;'):
            return ''.join(f'remaining {t} {self.remaining}\n' for t, _ in vm.CLEANUP_STEPS) + 'remaining owned 0\ndeleted 5\n'
        raise AssertionError('unexpected SQL')


def config(folder, users=(481, 482)):
    return dict(host='maps.labouffe.in', origin=ORIGIN, issuer=ISSUER, dev_otp_base='https://labouffe.in', ca_file='/x',
                users=list(users), state_dir=folder, compose='docker compose', connect='127.0.0.1')


class Harness(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.config = config(self.folder)
        self.database = FakeDatabase()
        self.original_psql = vm.psql
        vm.psql = self.database

    def tearDown(self):
        vm.psql = self.original_psql

    def run_main(self, command, edge=None, extra=()):
        edge = edge or FakeEdge(self.config)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = vm.main([command, base64.b64encode(json.dumps(self.config).encode()).decode(), *extra], edge_factory=lambda c: edge)
        return code, out.getvalue(), edge


class SeededCustomers(unittest.TestCase):
    def test_phone_is_the_dummydata_generators_customer_number(self):
        self.assertEqual(vm.phone(1), '8000000001')
        self.assertEqual(vm.phone(481), '8000000481')
        self.assertEqual(vm.phone(500), '8000000500')
        for outside in (0, 501, '481', None):
            with self.assertRaises(vm.Failure):
                vm.phone(outside)

    def test_dummydata_generator_still_numbers_customers_this_way(self):
        generator = Path('/Users/parthureddy/Documents/Food Delivery.nosync/Deployment/OracleDeployment/DummyData/generate_users_dummy_data.py')
        if not generator.is_file():
            self.skipTest('the Food Delivery checkout is not on this machine')
        source = generator.read_text()
        self.assertIn('for i in range(1, 501):', source)
        self.assertIn('phone = f"800000{str(i).zfill(4)}"', source)

    def test_users_keep_each_under_the_per_user_write_bound(self):
        # D4/E5: each procedure's writes shared so that each user stays under 40 a minute (the relay allows 60).
        self.assertEqual(driver.writes_per_user_per_minute(), {'P14-T005': 20.0, 'P14-T004': 30.0})
        self.assertTrue(all(v < driver.PER_USER_WRITE_LIMIT_PER_MINUTE for v in driver.writes_per_user_per_minute().values()))
        self.assertTrue(all(1 <= u <= 500 for u in driver.USERS))
        self.assertEqual(len(set(driver.USERS)), len(driver.USERS))


class ResignSchedule(unittest.TestCase):
    def test_renewal_happens_before_expiry(self):
        expiry = 10_000.0
        self.assertFalse(vm.sign_in_due(expiry, expiry - vm.RESIGN_MARGIN_S - 1))
        self.assertTrue(vm.sign_in_due(expiry, expiry - vm.RESIGN_MARGIN_S))
        self.assertTrue(vm.sign_in_due(expiry, expiry - 60), 'a session a minute from expiry must already be renewed')
        self.assertTrue(vm.sign_in_due(expiry, expiry))
        # The margin acts before the 5-minute idle expiry as well as the 15-minute absolute one.
        self.assertGreater(vm.RESIGN_MARGIN_S, 0)
        self.assertLess(vm.RESIGN_MARGIN_S, 300)

    def test_edge_expiry_with_nanoseconds_parses(self):
        self.assertEqual(vm.parse_rfc3339('1970-01-01T00:15:00.5Z'), 900.5)
        self.assertAlmostEqual(vm.parse_rfc3339('2026-12-14T10:00:00.123456789Z'), 1797242400.123456789, places=5)
        with self.assertRaises(vm.Failure):
            vm.parse_rfc3339('2026-12-14 10:00:00')

    def test_sign_in_budget_keeps_two_gateway_tokens_spare(self):
        now = 100_000.0
        self.assertTrue(vm.sign_ins_allowed([now - 10] * 13, now, 1))
        self.assertFalse(vm.sign_ins_allowed([now - 10] * 14, now, 1))
        self.assertTrue(vm.sign_ins_allowed([now - 3601] * 30, now, 1), 'sign-ins older than an hour no longer count')
        self.assertLessEqual(2 * vm.SIGN_IN_BUDGET, 30 - 2)


class SignIn(Harness):
    def test_sequence_is_the_browsers(self):
        code, out, edge = self.run_main('sign-in')
        self.assertEqual(code, 0, out)
        paths = [(m, p) for m, p, _ in edge.calls]
        self.assertEqual(paths[:5], [('GET', '/api/v1/maps-session/session'), ('POST', '/api/v1/maps-session/otp'),
                                     ('POST', '/api/v1/maps-session/login'), ('GET', '/api/v1/maps-session/session'),
                                     ('GET', '/api/v1/maps-session/session')])
        for method, path, headers in edge.calls:
            if method == 'POST':
                self.assertEqual(headers['Origin'], ORIGIN)
                self.assertEqual(len(headers['X-CSRF-Token']), 43)
        result = json.loads(out)
        self.assertEqual([r['user'] for r in result['sign_in']], [481, 482])
        self.assertTrue(all(not r['reused'] for r in result['sign_in']))
        registry = json.loads(Path(self.folder, 'subjects.json').read_text())
        self.assertEqual(registry, {'481': SUBJECTS[481], '482': SUBJECTS[482]})
        self.assertEqual(oct(Path(self.folder, 'sessions.json').stat().st_mode & 0o777), '0o600')
        self.assertEqual(oct(Path(self.folder).stat().st_mode & 0o777), '0o700')

    def test_valid_session_is_reused_without_spending_sign_in_tokens(self):
        edge = FakeEdge(self.config)
        self.run_main('sign-in', edge)
        before = len([c for c in edge.calls if c[1].endswith('/login')])
        code, out, _ = self.run_main('sign-in', edge)
        self.assertEqual(code, 0, out)
        self.assertEqual(len([c for c in edge.calls if c[1].endswith('/login')]), before)
        self.assertTrue(all(r['reused'] for r in json.loads(out)['sign_in']))

    def test_a_session_near_its_idle_expiry_is_refreshed_through_activity(self):
        edge = FakeEdge(self.config)
        self.run_main('sign-in', edge)
        for session in edge.sessions.values():
            session['expires_at'] = '2000-01-01T00:00:00Z'
        original = edge.route

        def route(method, path, cookies, headers, body):
            if path == '/api/v1/maps-session/activity':
                self.session_of = edge.session_of(cookies)
                self.session_of['expires_at'] = '2099-01-01T00:00:00Z'
            return original(method, path, cookies, headers, body)
        edge.route = route
        logins = len([c for c in edge.calls if c[1].endswith('/login')])
        code, out, _ = self.run_main('sign-in', edge)
        self.assertEqual(code, 0, out)
        activity = [c for c in edge.calls if c[1] == '/api/v1/maps-session/activity']
        self.assertEqual(len(activity), 2)
        self.assertTrue(all(h['Origin'] == ORIGIN and len(h['X-CSRF-Token']) == 43 for _, _, h in activity))
        self.assertEqual(len([c for c in edge.calls if c[1].endswith('/login')]), logins, 'no sign-in token spent')
        self.assertTrue(all(r['reused'] for r in json.loads(out)['sign_in']))

    def test_a_session_activity_cannot_save_is_signed_in_again(self):
        edge = FakeEdge(self.config)
        self.run_main('sign-in', edge)
        for session in edge.sessions.values():
            session['expires_at'] = '2000-01-01T00:00:00Z'
        code, out, _ = self.run_main('sign-in', edge)
        self.assertEqual(code, 0, out)
        self.assertTrue(all(not r['reused'] for r in json.loads(out)['sign_in']))

    def test_session_limit_replaces_only_a_session_this_tool_made(self):
        ours = str(uuid.uuid4())
        edge = FakeEdge(self.config, session_limit=[dict(id=str(uuid.uuid4()), device='Chrome on Mac', os='macOS', browser='Chrome'),
                                                    dict(id=ours, device=vm.DEVICE, os='linux', browser='load_users')])
        code, out, _ = self.run_main('sign-in', edge)
        self.assertEqual(code, 0, out)
        self.assertEqual(edge.replaced, ours)

    def test_session_limit_with_only_a_persons_sessions_is_refused(self):
        edge = FakeEdge(self.config, session_limit=[dict(id=str(uuid.uuid4()), device='Chrome on Mac', os='macOS', browser='Chrome')])
        code, out, _ = self.run_main('sign-in', edge)
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)['error_kind'], 'session_limit_foreign')

    def test_sign_in_stops_at_the_budget(self):
        Path(self.folder, 'sign-ins.json').write_text(json.dumps([vm.time.time() - 5] * vm.SIGN_IN_BUDGET))
        code, out, edge = self.run_main('sign-in')
        self.assertEqual(json.loads(out)['error_kind'], 'sign_in_budget')
        self.assertFalse([c for c in edge.calls if c[1].endswith('/otp')])


class Redaction(Harness):
    def secrets(self, edge):
        values = [vm.phone(u) for u in self.config['users']] + [OTP] + [SUBJECTS[u] for u in self.config['users']]
        for cookie, session in edge.sessions.items():
            values += [cookie, session['csrf']]
        return values

    def test_nothing_printed_holds_a_phone_otp_cookie_csrf_or_subject(self):
        for command in ('sign-in', 'approve', 'smoke'):
            code, out, edge = self.run_main(command, FakeEdge(self.config))
            self.assertEqual(code, 0, out)
            leaked = [v for v in self.secrets(edge) if v in out]
            self.assertEqual(leaked, [], command)
            self.assertNotIn('secret_in_output', out)
        # The metadata author field held a raw subject; it reaches stdout only scrubbed.
        self.assertIn('[REDACTED]', out)

    def test_emit_refuses_a_line_holding_a_secret(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            vm.emit(dict(error_kind=None, detail='otp ' + OTP), [OTP])
        self.assertEqual(json.loads(out.getvalue()), dict(error_kind='secret_in_output'))

    def test_driver_refuses_vm_output_and_receipts_holding_a_phone(self):
        self.assertEqual(driver.checked_output('{"x": "8000000481"}'), dict(error_kind='secret_in_output'))
        self.assertEqual(driver.checked_output('{"x": 1}\nVM_EXIT=0'), dict(x=1))
        original = driver.EVIDENCE
        driver.EVIDENCE = Path(self.folder)/'evidence'
        try:
            with self.assertRaises(SystemExit):
                driver.receipt('smoke', dict(note='8000000483'))
        finally:
            driver.EVIDENCE = original


class Approve(Harness):
    def test_rows_are_editor_approved_active_and_never_overwrite_an_actor(self):
        self.run_main('sign-in')
        code, out, _ = self.run_main('approve')
        self.assertEqual(code, 0, out)
        result = json.loads(out)['approve']
        self.assertEqual((result['ok'], result['approved'], result['conflicts']), (True, 2, 0))
        sql = self.database.statements[-1]
        self.assertIn("'editor',true,true", sql)
        self.assertIn('ON CONFLICT (issuer,subject) DO NOTHING', sql)
        self.assertNotIn('DO UPDATE', sql)
        self.assertEqual(sorted(re.findall(r"\('https://labouffe.in/identity/maps','([0-9a-f-]{36})'", sql)), sorted([SUBJECTS[481], SUBJECTS[482]]))

    def test_an_existing_actor_with_another_role_is_reported_not_changed(self):
        self.run_main('sign-in')
        self.database.actor_rows = [f'{SUBJECTS[481]} editor true true', f'{SUBJECTS[482]} publisher true true']
        code, out, _ = self.run_main('approve')
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)['approve']['conflicts'], 1)

    def test_literals_accept_only_uuids_and_the_issuer(self):
        for bad in ("x'); DROP TABLE spatial.actor_authorities; --", 'not-a-uuid', 'ABCDEF01-2345-4678-9ABC-DEF012345678', 'http://labouffe.in/identity/maps'):
            with self.assertRaises(vm.Failure):
                vm.literal(bad)


class Cleanup(Harness):
    def test_every_delete_is_bound_to_the_load_users_resources(self):
        subjects = [SUBJECTS[481], SUBJECTS[482]]
        sql = vm.cleanup_sql(ISSUER, subjects)
        doomed = re.search(r'CREATE TEMP TABLE doomed .*? AS (SELECT .*?);', sql).group(1)
        self.assertEqual(doomed, "SELECT id FROM spatial.resource_authorities WHERE owner_issuer='https://labouffe.in/identity/maps' "
                                 f"AND owner_subject IN ('{subjects[0]}','{subjects[1]}')")
        deletes = re.findall(r'^DELETE FROM (\S+) WHERE (.*);$', sql, re.M)
        self.assertEqual([t for t, _ in deletes], [t for t, _ in vm.CLEANUP_STEPS])
        for table, predicate in deletes:
            self.assertRegex(predicate, r'\(SELECT id FROM doomed(_events)?\)', table)
            self.assertNotRegex(predicate.replace('(SELECT id FROM doomed_events)', '').replace('(SELECT id FROM doomed)', ''), r'SELECT', table)
        self.assertLess(sql.index('BEGIN;'), sql.index('DELETE'))
        self.assertLess(sql.rindex('DELETE'), sql.index('COMMIT;'))

    def test_children_are_deleted_before_their_parents(self):
        order = [t for t, _ in vm.CLEANUP_STEPS]
        # (child, parent) pairs read from the migrations' foreign keys.
        for child, parent in [('spatial.mutation_receipts', 'spatial.permission_events'), ('spatial.mutation_outbox', 'spatial.permission_events'),
                              ('spatial.resource_invalidations', 'spatial.permission_events'),
                              ('spatial.permission_events', 'spatial.resource_authorities'), ('spatial.resource_grants', 'spatial.resource_authorities'),
                              ('spatial.metadata_record_revisions', 'spatial.metadata_objects'),
                              ('spatial.metadata_record_revisions', 'spatial.area_revisions'),
                              ('spatial.metadata_record_revisions', 'spatial.metadata_template_revisions'),
                              ('spatial.metadata_template_revisions', 'spatial.metadata_objects'),
                              ('spatial.metadata_objects', 'spatial.resource_authorities'),
                              ('spatial.area_publication_reviews', 'spatial.area_revisions'), ('spatial.area_repair_consents', 'spatial.area_revisions'),
                              ('spatial.area_revisions', 'spatial.area_records'), ('spatial.area_records', 'spatial.resource_authorities'),
                              ('spatial.delivery_jobs', 'spatial.resource_authorities'),
                              ('spatial.saved_places', 'spatial.resource_authorities')]:
            self.assertLess(order.index(child), order.index(parent), (child, parent))
        self.assertEqual(order[-1], 'spatial.resource_authorities')

    def test_a_subject_that_is_not_a_load_user_is_refused(self):
        self.run_main('sign-in')
        state = vm.State(self.folder)
        self.assertEqual(vm.load_subjects(state, [SUBJECTS[481]]), [SUBJECTS[481]])
        with self.assertRaises(vm.Failure) as refused:
            vm.cleanup(self.config, state, [SUBJECTS[481], SUBJECTS[7]])
        self.assertEqual(refused.exception.kind, 'not_a_load_user')
        self.assertFalse([s for s in self.database.statements if s.startswith('BEGIN;')], 'nothing may be deleted')

    def test_schema_with_an_unlisted_dependent_table_is_refused(self):
        self.run_main('sign-in')
        self.database.closure = sorted(self.database.closure + ['spatial.new_child'])
        result = vm.cleanup(self.config, vm.State(self.folder))
        self.assertEqual((result['ok'], result['error_kind'], result['missing']), (False, 'schema_drift', ['spatial.new_child']))
        self.assertFalse([s for s in self.database.statements if s.startswith('BEGIN;')])

    def test_rows_left_behind_fail_the_cleanup(self):
        self.run_main('sign-in')
        self.assertTrue(vm.cleanup(self.config, vm.State(self.folder))['ok'])
        self.database.remaining = 1
        self.assertFalse(vm.cleanup(self.config, vm.State(self.folder))['ok'])


class Smoke(Harness):
    def smoke(self, **edge_options):
        code, out, edge = self.run_main('smoke', FakeEdge(self.config, **edge_options))
        return code, json.loads(out), edge

    def test_round_per_user_then_cleanup(self):
        code, payload, edge = self.smoke()
        self.assertEqual(code, 0, payload)
        for row in payload['users']:
            self.assertTrue(all(row['checks'][name] for name in driver.SMOKE_CHECKS), row)
        writes = [c for c in edge.calls if c[0] in ('POST', 'PUT') and not c[1].startswith('/api/v1/maps-session/')]
        self.assertEqual(len(writes), 5 * len(self.config['users']))
        for method, path, headers in writes:
            if path != '/api/v1/spatial/relations':
                self.assertRegex(headers['Idempotency-Key'], r'^[A-Za-z0-9_-]{16,128}$')
        self.assertEqual(len({h['Idempotency-Key'] for _, p, h in writes if 'Idempotency-Key' in h}), 4 * len(self.config['users']))
        self.assertTrue([h for m, _, h in writes if m == 'PUT' and h.get('If-Match')])
        self.assertTrue(self.database.statements[-1].startswith('BEGIN;'), 'cleanup ends the smoke')
        self.assertTrue(payload['cleanup']['ok'])

    def test_wrong_relation_fails_the_user(self):
        code, payload, _ = self.smoke(relation='OVERLAP')
        self.assertFalse(any(row['checks']['relations'] for row in payload['users']))
        passed, assertions = driver.evaluate_smoke(payload, payload['bodies'], {'area 0': True}, users=(481, 482))
        self.assertFalse(passed)

    def test_cleanup_runs_even_when_a_write_fails(self):
        code, payload, _ = self.smoke(area_status=503)
        self.assertFalse(payload['users'][0]['checks']['create_a'])
        self.assertTrue(self.database.statements[-1].startswith('BEGIN;'))


class Evaluation(unittest.TestCase):
    def passing(self, users=(481, 482)):
        return dict(error_kind=None, users=[dict(user=u, checks={n: True for n in driver.SMOKE_CHECKS}) for u in users],
                    cleanup=dict(ok=True, remaining={'spatial.area_records': 0, 'owned': 0}))

    def bodies(self, users=(481, 482)):
        return dict(areas=[{}] * 4 * len(users), metadata=[{}] * len(users), relations=[{}] * len(users))

    def test_every_assertion_named_and_each_can_fail(self):
        users = (481, 482)
        passed, assertions = driver.evaluate_smoke(self.passing(), self.bodies(), {'area 0': True}, users)
        self.assertTrue(passed, assertions)
        breaks = {'no_error': lambda p, v: p.update(error_kind='maps_unreachable'),
                  'every_user_ran': lambda p, v: p['users'].pop(),
                  'user_481_replies_correct': lambda p, v: p['users'][0]['checks'].update(note=False),
                  'browser_accepts_every_reply': lambda p, v: v.update({'area 1': False}),
                  'browser_accepts_every_reply ': lambda p, v: p.update(short=True),
                  'cleanup_left_zero': lambda p, v: p['cleanup']['remaining'].update(owned=1)}
        for name, damage in breaks.items():
            payload, verdicts, bodies = json.loads(json.dumps(self.passing())), {'area 0': True}, self.bodies()
            damage(payload, verdicts)
            if payload.pop('short', False):
                bodies['metadata'].pop()
            passed, assertions = driver.evaluate_smoke(payload, bodies, verdicts, users)
            self.assertFalse(passed, name)
            self.assertFalse(assertions[name.strip()], name)

    def test_no_verdicts_is_not_acceptance(self):
        self.assertFalse(driver.evaluate_smoke(self.passing(), self.bodies(), {}, (481, 482))[0])

    def test_main_evaluates_the_bodies_the_vm_returned(self):
        # 14 Dec 2026, first live smoke: main took the bodies out of the payload before evaluating, so every reply the
        # browser accepted still failed browser_accepts_every_reply. This runs main's own plumbing on a passing payload.
        users = driver.USERS
        payload = dict(self.passing(users), bodies=self.bodies(users), command='smoke')
        seen = {}
        originals = driver.run_vm, driver.browser_verdicts, driver.receipt
        driver.run_vm = lambda command, extra=(): json.loads(json.dumps(payload))
        driver.browser_verdicts = lambda bodies: seen.setdefault('bodies', bodies) and {'area 0': True}
        driver.receipt = lambda command, body: seen.setdefault('receipt', body) and 'evidence/x.json'
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                code = driver.main(['smoke'])
        finally:
            driver.run_vm, driver.browser_verdicts, driver.receipt = originals
        self.assertEqual(seen['bodies'], self.bodies(users))
        self.assertEqual(code, 0, seen['receipt']['assertions'])
        self.assertNotIn('bodies', seen['receipt'], 'only body hashes are kept')
        self.assertEqual([row['user'] for row in seen['receipt']['users']], list(users), 'the per-user rows reach the receipt')


class BrowserValidators(unittest.TestCase):
    """web_private_check.mjs runs the browser's own checkers (CP-095); the fake's bodies have the live shapes."""
    def bodies(self):
        area = area_view(str(uuid.uuid4()), 1, dict(name='A', attributes=dict(purpose='p14'), geometry=vm.square(77.5, 12.95)))
        raw = json.dumps(dict(schema_version=1, subject_kind='custom_area', subject_id=area['id'], subject_revision='1', attributes=dict(note='n')))
        note = dict(id=str(uuid.uuid4()), revision=1, lifecycle='draft', document_json=raw, document_sha256=sha(raw))
        note['etag'] = f'"metadata:{note["id"]}:1"'
        other = str(uuid.uuid4())
        page = dict(crs='EPSG:4326', algorithm_version='postal-exact-wgs84-v1', analysis_sha256='c' * 64, total_count=1, returned_count=1,
                    next_cursor=None, results=[dict(id=other, relation='EDGE_NEIGHBOUR', shared_border_m=217.0, distance_m=0.0,
                                                    de9im='FF2F11212', within_3m_diagnostic=False)])
        return dict(areas=[area], metadata=[note], relations=[dict(value=page, candidates=[other])])

    def test_valid_bodies_are_accepted(self):
        self.assertEqual(driver.browser_verdicts(self.bodies()), {'area 0': True, 'metadata 0': True, 'relations 0': True})

    def test_each_kind_refuses_a_damaged_body(self):
        bodies = self.bodies()
        bodies['areas'][0]['document_sha256'] = 'f' * 64
        bodies['metadata'][0]['etag'] = '"metadata:x:1"'
        bodies['relations'][0]['value']['results'][0]['relation'] = 'TOUCHES'
        self.assertEqual(driver.browser_verdicts(bodies), {'area 0': False, 'metadata 0': False, 'relations 0': False})


if __name__ == '__main__':
    unittest.main()
