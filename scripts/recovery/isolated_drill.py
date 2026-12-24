#!/usr/bin/env python3
"""Recovery drills on the owned isolated stack (scripts/recovery/isolated_stack.py): XC-T020, P15-T031, P15-T011, P15-T030.

    python3 scripts/recovery/isolated_drill.py fence     # restore of the database alone, with lost security updates
    python3 scripts/recovery/isolated_drill.py rebuild   # the whole environment lost, rebuilt from copies kept outside it
    python3 scripts/recovery/isolated_drill.py logs      # P15-T008: private work and failures, then every log and metric is read
    python3 scripts/recovery/isolated_drill.py certificates   # P15-T020: expired internal certificates, then renewal

Both run the exact scripts of scripts/recovery/staging_restore.py (restore, journal aside/back, edge stop/fenced/normal,
scopes) against the isolated Compose project, so they test the live procedure's own steps. People, areas and road notes
are fixtures; the services, images, database schema, journal and Java sign-in are the product's. Nothing here reads or
writes anything outside that project and .tools/recovery-drill.

`fence`: T0 backup; then (T1, acknowledged) a grant is revoked, an area note and a road note are withdrawn, one person
signs out and a worker credential is revoked; then the database is replaced with T0. Variant B hides the security journal:
nothing protected may open. Variant A puts the journal back: scopes open only after the lost changes are applied again, on both
edges, and an old session, an old validator, an old export job or an old worker credential opens nothing. Then the same T0 copy is
restored once more, the journal's files with changes are removed and the same containers start again: closed, until an approval
signed by a throwaway administrator key says what to keep (P15-T031 step 5). An incomplete one opens nothing.

`rebuild`: all containers, volumes and settings of the project are removed after edits made since the last map
publication. What is left is the hourly backup, taken before three acknowledged security changes: the database and its journal
come back closed, and open by the administrator's approval. A first attempt without the security journal key must stay blocked. The recovery time runs from the declared
incident until public, editor and revoked-person journeys give the right answers.
"""
import argparse
import hashlib
import http.client
import json
import math
import os
import re
import secrets
import shlex
import shutil
import ssl
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'scripts/recovery'), str(ROOT/'scripts/deploy')]
import isolated_stack  # noqa: E402
import operate  # noqa: E402
import reapprove  # noqa: E402
import staging_restore as live  # noqa: E402

stack, PROJECT = isolated_stack.stack, isolated_stack.PROJECT
RUNTIME = stack.RUNTIME
VAULT = ROOT/'.tools/recovery-drill'
AUTHORITY = 'https://identity.local/maps'
ROAD = '71000000-0000-4000-8000-000000000001'
FENCED = 'RECOVERY_SECURITY_FENCED'
SQUARE = {'type': 'Polygon', 'coordinates': [[[77.6, 12.974], [77.606, 12.974], [77.606, 12.98], [77.6, 12.98], [77.6, 12.974]]]}
EDGES = tuple(f'{PROJECT}-edge-{n}' for n in range(1, isolated_stack.EDGES+1))
OBJECTIVES = json.loads((ROOT/'config/operator/recovery-objectives.v1.json').read_text())


class Failed(Exception):
    pass


def need(condition, what, *detail):
    if not condition:
        raise Failed(': '.join([what, *(str(d)[:600] for d in detail)]))


def docker(*args, input=None, check=True, timeout=300, binary=False):
    done = subprocess.run(['docker', *map(str, args)], input=input, capture_output=True, text=not binary, timeout=timeout)
    if check and done.returncode:
        raise Failed(f'docker {args[0]} failed: {done.stderr[-600:]}')
    return done.stdout


def compose():
    return ' '.join(shlex.quote(str(part)) for part in stack.compose_command())


def shell(script, **values):
    """One of the live procedure's scripts, run against this project. The VM has flock and an unpadded `wc`; the one lock here is ours alone."""
    shims = VAULT/'shims'
    shims.mkdir(parents=True, exist_ok=True)
    for name, body in (('flock', 'exit 0'), ('wc', '/usr/bin/wc "$@" | tr -d " "')):
        (shims/name).write_text(f'#!/bin/sh\n{body}\n')
        (shims/name).chmod(0o755)
    rendered = live.render(script, compose=compose(), **values)
    done = subprocess.run(['bash', '-c', rendered], capture_output=True, text=True, timeout=900, env={**os.environ, 'PATH': f'{shims}:{os.environ["PATH"]}'})
    need(done.returncode == 0, 'live script', done.stderr[-600:])
    return done.stdout


def sql(query, database='maps'):
    return docker('exec', '-i', f'{PROJECT}-database-1', 'psql', '-X', '-At', '-v', 'ON_ERROR_STOP=1', '-U', 'maps_bootstrap', '-d', database, input=query).strip()


def wait(condition, seconds, what):
    end = time.monotonic()+seconds
    while time.monotonic() < end:
        value = condition()
        if value:
            return value
        time.sleep(0.3)
    raise Failed('timed out: '+what)


class Person:
    """A browser's view of the stack: cookies, CSRF value, and every request through proxy, gateway and edge."""
    refused_sign_ins = []  # a person tries again after AUTHORITY_UNAVAILABLE; the report says how often that was needed
    waited_s = 0  # for the product's own per-person limits
    phones = 9100000000+secrets.randbelow(80_000_000)

    def __init__(self, name):
        self.name, self.cookies, self.csrf, self.subject = name, {}, '', None

    def request(self, method, path, value=None, headers=None, raw=None):
        origin = f'https://localhost:{json.loads(stack.STATE.read_text())["port"]}'
        sent = {} if method in ('GET', 'HEAD') else {'Origin': origin, 'X-CSRF-Token': self.csrf, 'Idempotency-Key': secrets.token_hex(16)}
        sent.update(headers or {})
        if self.cookies:
            sent['Cookie'] = '; '.join(f'{k}={v}' for k, v in self.cookies.items())
        body = raw
        if value is not None:
            body, sent['Content-Type'] = json.dumps(value, separators=(',', ':')).encode(), 'application/json'
        context = ssl.create_default_context(cafile=str(RUNTIME/'control/caddy-root.pem'))
        connection = http.client.HTTPSConnection('localhost', int(origin.rsplit(':', 1)[1]), context=context, timeout=30)
        try:
            connection.request(method, path, body, sent)
            answer = connection.getresponse()
            data = answer.read(4 << 20)
            for key, line in answer.getheaders():
                if key.lower() == 'set-cookie':
                    name, cookie = line.split(';', 1)[0].split('=', 1)
                    self.cookies.pop(name, None) if not cookie else self.cookies.__setitem__(name, cookie)
            try:
                decoded = json.loads(data)
            except ValueError:
                decoded = {}
            error = decoded.get('error') if isinstance(decoded, dict) else None
            code = error.get('code') if isinstance(error, dict) else decoded.get('code') if isinstance(decoded, dict) else None
            return dict(status=answer.status, body=decoded, raw=data, code=code, headers={k.lower(): v for k, v in answer.getheaders()})
        finally:
            connection.close()

    def expect(self, status, *args, **named):
        answer = self.request(*args, **named)
        if answer['status'] == 429 and status != 429:
            # The per-person limit: wait as long as the answer says, once.
            pause = min(int(answer['headers'].get('retry-after', '60')), 60)
            Person.waited_s += pause
            time.sleep(pause+1)
            answer = self.request(*args, **named)
        need(answer['status'] == status, f'{self.name} {args[0]} {args[1].split("?")[0]}', answer['status'], answer['code'])
        return answer

    def session(self):
        answer = self.expect(200, 'GET', '/api/v1/maps-session/session')
        self.csrf = answer['body'].get('csrf', '')
        return answer['body']

    def sign_in(self, role=None, publisher=None):
        Person.phones += 1
        phone = publisher['phone'] if publisher else getattr(self, 'phone', None) or str(Person.phones)
        self.phone, self.cookies, replace = phone, {}, None
        self.session()
        for _ in range(4):
            self.expect(200, 'POST', '/api/v1/maps-session/otp', {'phone_number': phone})
            code = docker('exec', f'{PROJECT}-identity-cache-1', 'redis-cli', '--raw', 'GET', f'OTP:{phone}:LOGIN').strip()
            login = {'phone_number': phone, 'otp': code, 'device_info': 'owned recovery drill', **({'publisher_password': publisher['password']} if publisher else {}),
                     **({'replace_session_id': replace} if replace else {})}
            answer = self.request('POST', '/api/v1/maps-session/login', login)
            if answer['status'] == 409 and answer['code'] == 'SESSION_LIMIT':
                replace = answer['body']['sessions'][0]['id']
                continue
            if (answer['status'], answer['code']) == (503, 'AUTHORITY_UNAVAILABLE'):
                Person.refused_sign_ins.append(self.name)
                time.sleep(1)
                continue
            break
        need(answer['status'] == 200, f'{self.name} sign-in', answer['status'], answer['code'])
        self.subject = self.session()['subject']
        if role:
            for schema in ('spatial', 'routing'):
                sql(f"INSERT INTO {schema}.actor_authorities(issuer,subject,role,approved) VALUES('{AUTHORITY}','{self.subject}','{role}',true) "
                    f"ON CONFLICT (issuer,subject) DO UPDATE SET role='{role}',approved=true,active=true,epoch={schema}.actor_authorities.epoch+1;")
        return self

    def copy(self):
        twin = Person(self.name+' (session from before the loss)')
        twin.cookies, twin.csrf, twin.subject = dict(self.cookies), self.csrf, self.subject
        return twin


def public_paths():
    """TileJSON, one tile, one style and the capabilities: what must keep answering while everything else is fenced."""
    assets = json.loads((RUNTIME/'map-assets/assets.json').read_text())
    manifest = (RUNTIME/'map-assets/bundle/manifest.json').read_bytes()
    revision = hashlib.sha256(manifest+b'\n'+assets['tilejson'].encode()+b'\n'+assets['public_url'].encode()).hexdigest()
    tilejson = '/'+assets['tilejson'].split('/', 3)[3]
    n = 2**14
    x, y = int((77.6+180)/360*n), int((1-math.asinh(math.tan(math.radians(12.98)))/math.pi)/2*n)
    return {'tilejson': tilejson, 'tile': tilejson.removesuffix('basemap.json')+f'tiles/14/{x}/{y}.mvt',
            'style': f'/assets/{revision}/styles/streets.json', 'capabilities': '/api/v1/capabilities'}


class World:
    """People and records made through the product's own API, with one random mark per record to look for in every answer."""

    def __init__(self):
        self.tag = 'DRILL-'+secrets.token_hex(5)
        self.mark = {k: f'{self.tag}-{k}' for k in ('AREA', 'ADDRESS', 'AREANOTE', 'ROADNOTE', 'DRAFT', 'LOSTEDIT', 'NEWEST')}
        self.publisher = json.loads((RUNTIME/'control/publisher-login.json').read_text())
        self.owner = Person('owner').sign_in('publisher', self.publisher)
        self.viewer, self.leaver, self.guest = Person('viewer').sign_in('viewer'), Person('leaver').sign_in('viewer'), Person('guest')
        self.guest.session()
        sql(f"INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions) VALUES('{ROAD}','{AUTHORITY}','{self.owner.subject}',ARRAY['read','edit']) "
            'ON CONFLICT (resource_id,issuer,subject) DO UPDATE SET permissions=EXCLUDED.permissions')
        self.seed()

    def note(self, base, kind, subject, revision, text):
        value = {'schema_version': 1, 'subject_kind': kind, 'subject_id': subject, 'subject_revision': str(revision), 'attributes': {'title': 'Recovery drill', 'note': text}}
        made = self.owner.expect(200, 'POST', f'/api/v1/{base}/records', value)
        return dict(base=base, id=made['body']['resource_id'], etag=made['headers']['etag'], value=value)

    def change(self, note, action):
        done = self.owner.expect(200, 'POST', f'/api/v1/{note["base"]}/records/{note["id"]}/{action}', {}, headers={'If-Match': note['etag'], 'X-Change-Reason': f'{self.tag}-{action}'})
        note['etag'] = done['headers']['etag']
        return done['body']

    def grant(self, person, permissions):
        revision = int(sql(f"SELECT revision FROM spatial.resource_authorities WHERE id='{self.area}'"))
        change = {'action': 'grant', 'permissions': permissions} if permissions else {'action': 'revoke'}
        return self.owner.expect(200, 'POST', f'/api/v1/resource-grants/area/{self.area}', {**change, 'subject': person.subject, 'revision': revision})['body']

    def directions(self, person):
        caps = person.expect(200, 'GET', '/api/v1/routes/capabilities')['body']
        need(caps.get('graph_release'), 'no routing graph')
        return person.request('POST', '/api/v1/routes/directions', {'locations': [{'lon': 77.65, 'lat': 12.95}, {'lon': 77.655, 'lat': 12.95}], 'profile': 'car',
                              'graph_release': caps['graph_release'], 'coverage_snapshot': caps['coverage_snapshot'], 'profile_gate': caps['profile_gate'], 'exclude_ferries': False})

    def seed(self):
        made = self.owner.expect(200, 'POST', '/api/v1/areas', {'name': self.tag+' area', 'geometry': SQUARE, 'attributes': {'mark': self.mark['AREA']},
                                 'address': {'formatted': self.mark['ADDRESS']}})
        self.area = made['body']['id']
        self.grant(self.viewer, ['read', 'export'])
        self.grant(self.leaver, ['read', 'export'])
        catalog = self.owner.expect(200, 'GET', '/api/v1/roads/catalog/'+ROAD)['body']
        self.section = self.owner.expect(200, 'POST', '/api/v1/roads/sections', {**{k: catalog[k] for k in ('graph_release', 'profile_release', 'catalog_sha256')},
            'selection': {'road_id': ROAD, 'scope': 'interval', 'direction': 'selected', 'method': 'selected_edges', 'confidence_permille': 1000,
                          'spans': [{'edge_id': catalog['edges'][0]['edge_id'], 'from_ppm': 200000, 'to_ppm': 800000}], 'anchors': [[77.651, 12.95], [77.654, 12.95]]}})['body']
        self.area_note = self.note('metadata', 'custom_area', self.area, 1, self.mark['AREANOTE'])
        self.road_note, self.draft = (self.note('road-metadata', 'road_section', self.section['resource_id'], self.section['revision'], self.mark[k]) for k in ('ROADNOTE', 'DRAFT'))
        for note in (self.area_note, self.road_note):
            self.change(note, 'publish')
        route = self.directions(self.guest)
        need(route['status'] == 200 and route['body'].get('save_selection'), 'directions', route['status'], route['code'])
        self.inspection = f'/api/v1/inspection/public-routes/{route["body"]["save_selection"]}/0'
        # One export finished and one still waiting when the backup is taken.
        queue = lambda: self.viewer.expect(202, 'POST', f'/api/v1/resources/{self.area}/export-jobs', raw=b'')['body']['id']  # noqa: E731
        self.finished, self.waiting = queue(), queue()
        self.viewer.expect(200, 'POST', f'/api/v1/resource-jobs/{self.finished}/execute', raw=b'')
        self.worker = secrets.token_hex(32)
        self.worker_sha = hashlib.sha256(self.worker.encode()).hexdigest()
        sql(f"WITH c AS (INSERT INTO spatial.machine_clients(id,requests_per_minute) VALUES(gen_random_uuid(),60) RETURNING id) "
            f"INSERT INTO spatial.machine_credentials(token_sha256,client_id,scope,expires_at) SELECT '{self.worker_sha}',id,'jobs:execute',now()+interval '2 hours' FROM c")

    def protected(self):
        a, s = self.area, self.section['resource_id']
        search = '/api/v1/search/resources?q='+self.tag
        return {'viewer_area': ('viewer', f'/api/v1/areas/{a}'), 'viewer_export': ('viewer', f'/api/v1/resources/{a}/export'), 'viewer_search': ('viewer', search),
                'viewer_job': ('viewer', f'/api/v1/resource-jobs/{self.finished}/download'), 'leaver_area': ('leaver', f'/api/v1/areas/{a}'),
                'owner_area': ('owner', f'/api/v1/areas/{a}'), 'owner_export': ('owner', f'/api/v1/resources/{a}/export'), 'owner_search': ('owner', search),
                'owner_history': ('owner', f'/api/v1/metadata/records/{self.area_note["id"]}/history'), 'owner_road_notes': ('owner', f'/api/v1/road-metadata/sections/{s}'),
                'owner_draft': ('owner', f'/api/v1/road-metadata/records/{self.draft["id"]}'), 'owner_section': ('owner', f'/api/v1/roads/sections/{s}'),
                'public_area_note': ('guest', f'/api/v1/metadata/public/{self.area_note["id"]}'), 'route_road_notes': ('guest', self.inspection)}

    def people(self):
        return dict(owner=self.owner, viewer=self.viewer, leaver=self.leaver, guest=self.guest)

    def matrix(self, people, validators=None):
        out = {}
        for name, (who, path) in self.protected().items():
            headers = {'If-None-Match': validators[name]} if validators and validators.get(name) else None
            answer = people[who].request('GET', path, headers=headers)
            out[name] = dict(status=answer['status'], code=answer['code'], etag=answer['headers'].get('etag'), marks=sorted(k for k, v in self.mark.items() if v.encode() in answer['raw']),
                             lifecycles=sorted(set(re.findall(r'"lifecycle":"([a-z]+)"', answer['raw'].decode('utf-8', 'replace')))))
        return out


def public_ok(world, paths):
    for name, path in paths.items():
        world.guest.expect(200, 'GET', path)


def drained():
    wait(lambda: sql('SELECT (SELECT count(*) FROM spatial.mutation_outbox WHERE delivered_at IS NULL)+(SELECT count(*) FROM routing.mutation_outbox WHERE delivered_at IS NULL)') == '0', 60, 'outbox delivered')


def dump_maps():
    """The hourly backup's own command (operate.py), with the name and checksum file the restore step asks for."""
    name = time.strftime('maps-%Y%m%dT%H%M%SZ.dump', time.gmtime())
    data = docker('exec', f'{PROJECT}-database-1', 'pg_dump', '-U', 'maps_bootstrap', '-d', 'maps', '-Fc', binary=True)
    (VAULT/name).write_bytes(data)
    (VAULT/(name+'.sha256')).write_text(f'{hashlib.sha256(data).hexdigest()}  {name}\n')
    return name


def summary(checks, what):
    need(all(checks.values()), what, checks)
    return checks


def lose(world):
    """T1: acknowledged security updates that the T0 backup does not hold."""
    acks = {'revoke': world.grant(world.viewer, None), 'withdraw_area_note': world.change(world.area_note, 'withdraw'), 'withdraw_road_note': world.change(world.road_note, 'withdraw')}
    world.leaver.expect(200, 'POST', '/api/v1/maps-session/logout', raw=b'')
    sql(f"UPDATE spatial.machine_credentials SET revoked=true WHERE token_sha256='{world.worker_sha}'")
    return {k: dict(event_id=v['event_id'], epoch=v['epoch']) for k, v in acks.items()}


def journal_lines():
    raw = docker('run', '--rm', '--pull', 'never', '--network', 'none', '--user', '0:0', '--entrypoint', 'sh', '-v', f'{PROJECT}_security_journal:/j:ro',
                 docker('inspect', '--format', '{{.Image}}', f'{PROJECT}-database-1').strip(), '-c', 'cat /j/*.jsonl')
    return [json.loads(line) for line in raw.splitlines() if line.strip()]


def lost_file_restart(world, paths, people, validators):
    """T0 is back in the database. The files with the recorded changes are lost and the same two edges start again, as after a
    crash. Nothing opens."""
    began, files = time.time(), {l['instance'] for l in journal_lines() if l['kind'] == 'mutation'}
    need(files, 'no journal file holds a change')
    docker('run', '--rm', '--pull', 'never', '--network', 'none', '--user', '0:0', '--entrypoint', 'rm', '-v', f'{PROJECT}_security_journal:/j',
           docker('inspect', '--format', '{{.Image}}', f'{PROJECT}-database-1').strip(), *(f'/j/{f}.jsonl' for f in sorted(files)))
    edges, started = (f'{PROJECT}-edge-1', f'{PROJECT}-edge-2'), time.time()
    names = lambda: [docker('inspect', '--format', '{{.Id}} {{.Config.Hostname}}', e).strip() for e in edges]  # noqa: E731
    before = names()
    docker('restart', *edges)
    need(names() == before, 'the edges are not the same containers')
    return dict(files_lost=len(files), same_containers=True, **stays_closed(world, paths, people, validators, started), elapsed_s=round(time.time()-began, 1))


def stays_closed(world, paths, people, validators, started):
    time.sleep(12)
    fenced_everywhere(world, paths, people, validators)
    seen = scope_events(started)
    need(seen and all(e['msg'] != 'recovery_scope_opened' for e in seen) and {e['error_kind'] for e in seen} == {'journal_coverage'}, 'a scope without its history', seen[:2])
    return dict(fenced_for_s=round(time.time()-started, 1), refusals=len(seen), cause='journal_coverage', protected_paths=len(world.protected()))


def journal_back(name, whole):
    text = shell(live.JOURNAL_BACK_SCRIPT, volume=f'{PROJECT}_security_journal', backups=VAULT, name=name)
    summary(live.journal_checks(text, 'back'), 'journal back')
    values = live.lines(text)[0]
    need(values['whole'] == whole, 'the copy came back as the wrong kind', values)
    return dict(name=name, sha256=values['sha256'], whole=whole)


def hourly_journal(dump, image):
    """The hourly backup's journal copy, by its own code (operate.py), named after the dump it goes with."""
    name = dump.replace('maps-', 'journal-').replace('.dump', '.tar')
    work = Path(tempfile.mkdtemp(prefix='hourly-', dir=VAULT))  # a failed run keeps its own
    volume, copy = work/'volume', work/'copy'
    tar(f'{PROJECT}_security_journal', 'hourly-volume.tar', image)
    volume.mkdir()
    subprocess.run(['tar', '-C', str(volume), '-xf', str(VAULT/'hourly-volume.tar')], check=True)
    subprocess.run([sys.executable, '-c', operate.JOURNAL_COPY_PY, str(volume), str(copy)], check=True)
    subprocess.run(['tar', '-C', str(copy), '--uid', '65532', '--gid', '65532', '-cf', str(VAULT/name), '.'], check=True, env={**os.environ, 'COPYFILE_DISABLE': '1'})  # macOS tar would add ._ files
    (VAULT/(name+'.sha256')).write_text(f'{hashlib.sha256((VAULT/name).read_bytes()).hexdigest()}  {name}\n')
    return name


def edges_up(mode, project_logs=True):
    text = shell(live.EDGE_SCRIPT, mode=mode)
    summary(live.edge_checks(text, mode), f'edge {mode}')
    return live.instant(live.lines(text)[0], 'edge_start_requested_at')


def scope_events(since):
    return live.lines(shell(live.SCOPES_SCRIPT, since=int(since)))[2]


def reopened(since, limit=120):
    """Both edges opened every scope. Seconds from the start request to the first and the last opening."""
    from datetime import datetime
    def done():
        opened = [e for e in scope_events(since) if e['msg'] == 'recovery_scope_opened']
        return opened if len(opened) == len(EDGES)*live.SCOPES else None
    times = [datetime.fromisoformat(e['time'][:26].rstrip('Z')+'+00:00').timestamp() for e in wait(done, limit, 'every scope open on both edges')]
    return dict(first_scope_s=round(min(times)-since, 2), every_scope_s=round(max(times)-since, 2), scopes_opened=len(times))


def fenced_everywhere(world, paths, people, validators):
    for label, given in (('plain', None), ('conditional', validators)):
        for name, answer in world.matrix(people, given).items():
            need((answer['status'], answer['code']) == (503, FENCED) and not answer['marks'] and not answer['etag'], f'{name} not fenced ({label})', answer)
    for path, value in ((f'/api/v1/resource-grants/area/{world.area}', {'action': 'grant', 'subject': world.viewer.subject, 'revision': 1, 'permissions': ['read']}),
                        (f'/api/v1/metadata/records/{world.area_note["id"]}/publish', {}), (f'/api/v1/resource-jobs/{world.waiting}/execute', None)):
        answer = people['owner'].request('POST', path, value, raw=b'' if value is None else None)
        need(answer['status'] == 503, 'a write passed the fence', path, answer['status'], answer['code'])
    need(world.directions(people['guest'])['status'] == 503, 'directions passed the fence')
    public_ok(world, paths)


def old_sessions_dead(world, people):
    for who in ('owner', 'viewer', 'leaver'):
        need(not people[who].session().get('authenticated'), f'the {who} session from before the loss still works')
    for name, answer in world.matrix(people).items():
        who = world.protected()[name][0]
        need(who == 'guest' or answer['status'] in (401, 403, 404) and not answer['marks'], f'{name} answered an old session', answer)


def current_state(world):
    """What newly signed-in people get once the lost changes are applied again."""
    m = world.matrix(world.people())
    for name in ('viewer_area', 'viewer_export', 'viewer_job'):
        need(m[name]['status'] == 404 and not m[name]['marks'], f'{name}: the revoked grant works again', m[name])
    need(not m['viewer_search']['marks'], 'search shows a revoked area', m['viewer_search'])
    need(m['leaver_area']['status'] == 200, 'a person who still has the grant lost it', m['leaver_area'])
    need(m['public_area_note']['status'] == 404, 'the withdrawn area note is public again', m['public_area_note'])
    need(m['route_road_notes']['status'] == 200 and not m['route_road_notes']['marks'], 'the withdrawn road note is on the route again', m['route_road_notes'])
    need(all(m[n]['status'] == 200 for n in ('owner_area', 'owner_export', 'owner_history', 'owner_draft', 'owner_section', 'owner_road_notes')), 'the owner lost access', {k: v['status'] for k, v in m.items()})
    need('DRAFT' in m['owner_draft']['marks'], 'the saved road note is gone', m['owner_draft'])
    need('withdrawn' in m['owner_road_notes']['lifecycles'], 'the road note is not withdrawn', m['owner_road_notes'])
    job = world.viewer.request('POST', f'/api/v1/resource-jobs/{world.waiting}/execute', raw=b'')
    need(job['status'] in (403, 404) and not any(v.encode() in job['raw'] for v in world.mark.values()), 'an export waiting since before the loss ran', job['status'], job['code'])
    binding = json.loads(world.owner.expect(200, 'GET', f'/api/v1/roads/sections/{world.section["resource_id"]}')['body']['document_json'])
    caps = world.guest.expect(200, 'GET', '/api/v1/routes/capabilities')['body']
    need(binding['graph_release'] == caps['graph_release'] and binding['state'] == 'matched', 'the saved road section does not fit the served graph', binding['state'])
    route = world.directions(world.guest)
    need(route['status'] == 200 and route['body'].get('routes'), 'directions', route['status'], route['code'])
    need(sql('SELECT count(*) FROM spatial.machine_credentials WHERE NOT revoked') == '0', 'a worker credential from the backup is live')
    return {k: v['status'] for k, v in m.items()}


def journeys(world, mark):
    """Editor and public work after the restore: new area, edit, note, publish, public read, withdraw."""
    owner = world.owner
    made = owner.expect(200, 'POST', '/api/v1/areas', {'name': mark, 'geometry': SQUARE, 'attributes': {'mark': mark}})
    fresh = made['body']['id']
    owner.expect(200, 'GET', f'/api/v1/areas/{fresh}')
    note = world.note('metadata', 'custom_area', fresh, 1, mark)
    world.change(note, 'publish')
    wait(lambda: mark.encode() in world.guest.request('GET', f'/api/v1/metadata/public/{note["id"]}')['raw'], 20, 'a new public note')
    world.change(note, 'withdraw')
    wait(lambda: world.guest.request('GET', f'/api/v1/metadata/public/{note["id"]}')['status'] == 404, 20, 'the new note withdrawn')


def events():
    return {s: int(sql(f'SELECT count(*) FROM {s}.permission_events')) for s in ('spatial', 'routing')}


def replayed_once(world):
    for schema, resource, operation in (('spatial', world.area, 'revoke'), ('spatial', world.area_note['id'], 'withdraw'), ('routing', world.road_note['id'], 'withdraw')):
        need(sql(f"SELECT count(*) FROM {schema}.permission_events WHERE resource_id='{resource}' AND operation='{operation}'") == '1', f'{operation} applied more than once')
        need(sql(f"SELECT i.epoch=a.epoch FROM {schema}.resource_authorities a JOIN {schema}.resource_invalidations i ON i.resource_id=a.id WHERE a.id='{resource}'") == 't', 'a projection is behind the reconciled state', operation)


def sign_in_again(world):
    world.owner.sign_in(publisher=world.publisher)
    world.viewer.sign_in()
    world.leaver.sign_in()


def restore_t0(world, dump, t0_events):
    """The live restore step. Afterwards the database holds the stale grant and both notes, as if nothing had been withdrawn."""
    text = shell(live.RESTORE_SCRIPT, name=dump, backups=VAULT, writers=' '.join(live.WRITERS), data_writers='spatial routing', version=operate.VERSION_SQL,
                 invalidate=live.INVALIDATE_SQL, left=live.LEFT_SQL)
    done = dict(dump=dump, sha256=(VAULT/(dump+'.sha256')).read_text()[:64], checks=summary(live.restore_checks(text, dump), 'restore '+','.join(live.lines(text)[1])), **live.restore_timing(text))
    stale = sql(f"SELECT count(*) FROM spatial.resource_grants WHERE resource_id='{world.area}' AND subject='{world.viewer.subject}'")
    notes = [sql(f"SELECT publication FROM {s}.resource_authorities WHERE id='{n['id']}'") for s, n in (('spatial', world.area_note), ('routing', world.road_note))]
    need(stale == '1' and notes == ['published']*2 and events() == t0_events, 'the restored database should not know the lost changes', stale, notes)
    return done


def decide(plan, world):
    """The administrator's decisions in this drill: end the viewer's access and both notes, keep the rest."""
    need(plan['items'] and all(i['decision'] == 'close' for i in plan['items']), 'a new plan must close everything')
    ended = {(world.area, world.viewer.subject), (world.area_note['id'], None), (world.road_note['id'], None)}
    listed = {(i['id'], (i.get('grantee') or {}).get('subject')) for i in plan['items']}
    need(ended <= listed and (world.area, world.leaver.subject) in listed, 'the plan does not list what is open', len(listed))
    for item in plan['items']:
        if (item['id'], (item.get('grantee') or {}).get('subject')) not in ended:
            item['decision'] = 'keep'
    return len(ended)


def approved_edges(plan, key):
    """Sign the plan and start both edges with it, as the live step does."""
    from datetime import datetime, timezone
    approver = reapprove.public_key(key.with_suffix('.pub'))
    approval = reapprove.sign(reapprove.statement(plan, datetime.now(timezone.utc)), key, approver)
    path = VAULT/'approval.json'
    reapprove.private(path, approval)
    text = shell(live.EDGE_APPROVED_SCRIPT, secrets=f'{PROJECT}_edge_secrets', approval=path, approver=approver, approval_file=live.APPROVAL_FILE)
    summary(live.edge_checks(text, 'approved'), 'edge approved '+','.join(live.lines(text)[1]))
    return live.instant(live.lines(text)[0], 'edge_start_requested_at'), reapprove.summary(approval)


def reapproval(world, paths, old, validators, t0_events):
    """P15-T031 step 5, on fenced edges without their history: only the administrator's signed list opens anything."""
    began, key = time.time(), VAULT/'approver'
    subprocess.run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-C', 'throwaway drill approver', '-f', str(key)], check=True, capture_output=True)
    read = lambda: reapprove.read_plan(shell(reapprove.PLAN_SCRIPT, volume=f'{PROJECT}_security_journal', plan_sql=reapprove.PLAN_SQL))  # noqa: E731
    plan = read()
    closing = decide(plan, world)
    listed = dict(items=len(plan['items']), accounts=len(plan['accounts']))
    # One account left out: both edges refuse the whole list, in every scope.
    started, _ = approved_edges(dict(plan, accounts=plan['accounts'][1:]), key)
    time.sleep(12)
    fenced_everywhere(world, paths, old, validators)
    seen = scope_events(started)
    need(seen and all(e['msg'] != 'recovery_scope_opened' for e in seen) and {e['error_kind'] for e in seen} == {'approval_incomplete'}, 'an incomplete approval', seen[:2])
    need(read()['ledgers'] == plan['ledgers'], 'a refused approval changed a ledger')

    started, signed = approved_edges(plan, key)
    opened = reopened(started)
    modes = {e.get('mode') for e in scope_events(started) if e['msg'] == 'recovery_scope_opened'}
    need(modes == {'reapproval'} and signed['closed'] == closing, 'the scopes did not open by the approval', modes, signed)
    old_sessions_dead(world, old)
    sign_in_again(world)
    answers = current_state(world)
    public_ok(world, paths)
    after = events()
    need(sum(after.values()) == sum(t0_events.values())+closing, 'two edges closed something twice', t0_events, after)
    replayed_once(world)

    # Started again without the approval, the journal is enough for the scopes that were reviewed.
    shell(live.EDGE_SCRIPT, mode='stop')
    again = edges_up('fenced')
    restart = reopened(again)
    need({e.get('mode') for e in scope_events(again) if e['msg'] == 'recovery_scope_opened'} == {'history'} and events() == after, 'a restart after the approval', events())
    current_state(world)
    return dict(signed, listed=listed, incomplete_list='refused: approval_incomplete', opened=opened, answers=answers, restart_without_approval=restart, elapsed_s=round(time.time()-began, 1))


def fence(report):
    paths, world = public_paths(), World()
    public_ok(world, paths)
    before = world.matrix(world.people())
    need(all(v['status'] == 200 for v in before.values()), 'T0 state', {k: v['status'] for k, v in before.items()})
    need('AREANOTE' in before['public_area_note']['marks'] and 'ROADNOTE' in before['route_road_notes']['marks'], 'T0 notes are not public')
    drained()
    restore_point, t0_events, dump = time.time(), events(), dump_maps()
    acks = lose(world)
    drained()
    need(world.viewer.request('GET', f'/api/v1/areas/{world.area}')['status'] == 404, 'the revoke did not take effect')
    named = {l['entry']['Receipt']['event_id'] for l in journal_lines() if l['kind'] == 'mutation'}
    need(all(a['event_id'] in named for a in acks.values()), 'an acknowledged change is not in the journal')
    old = {k: v.copy() for k, v in world.people().items()}
    validators = {k: v['etag'] for k, v in before.items()}
    incident = time.time()
    report['timeline'] = dict(restore_point=restore_point, incident=incident, data_loss_window_s=round(incident-restore_point, 1))
    report['lost_security_updates'] = acks

    report['restore'] = restore_t0(world, dump, t0_events)
    report['restored_without_updates'] = dict(stale_grant=1, notes=['published']*2, events=t0_events)

    text = shell(live.JOURNAL_ASIDE_SCRIPT, volume=f'{PROJECT}_security_journal', backups=VAULT)
    summary(live.journal_checks(text, 'aside'), 'journal aside')
    journal = live.lines(text)[0]['journal']
    started = edges_up('fenced')
    report['variant_b'] = stays_closed(world, paths, old, validators, started)
    shell(live.EDGE_SCRIPT, mode='stop')
    report['journal'] = journal_back(journal, 'yes')
    started = edges_up('fenced')
    report['variant_a'] = reopened(started)
    old_sessions_dead(world, old)
    sign_in_again(world)
    report['variant_a']['answers'] = current_state(world)
    report['timeline']['useful_recovery_s'] = round(time.time()-incident, 1)
    need(report['timeline']['useful_recovery_s'] <= OBJECTIVES['rto_s'] and incident-restore_point <= OBJECTIVES['rpo_s'], 'recovery objectives', report['timeline'])
    report['objectives'] = {k: OBJECTIVES[k] for k in ('rto_s', 'rpo_s')}
    report['recovery_events'] = scope_events(started)
    replayed_once(world)
    after = events()

    shell(live.EDGE_SCRIPT, mode='stop')
    report['repeat'] = reopened(edges_up('fenced'))
    need(events() == after, 'a second reconciliation changed state', after, events())
    # The same copy again, now with a file of the journal lost: closed, then opened by the administrator's approval only.
    report['restore_again'] = restore_t0(world, dump, t0_events)
    report['lost_file_restart'] = lost_file_restart(world, paths, old, validators)
    need(events() == t0_events, 'the restart after a lost file changed state', t0_events, events())
    report['reapproval'] = reapproval(world, paths, old, validators, t0_events)
    edges_up('normal')
    current_state(world)
    old_sessions_dead(world, old)
    journeys(world, world.mark['NEWEST'])
    public_ok(world, paths)


VOLUMES = ('security_journal', 'edge_secrets', 'gateway_secrets', 'database_tls', 'martin_secrets', 'proxy_data', 'publisher_keys', 'identity_secrets')


def make_volume(volume):
    project = volume.startswith(PROJECT+'_')
    labels = ['--label', f'com.docker.compose.project={PROJECT}', '--label', f'com.docker.compose.volume={volume.removeprefix(PROJECT+"_")}'] if project else ['--label', 'maps.local.feature=routing']
    docker('volume', 'create', *labels, volume)


def tar(volume, name, image, back=False):
    command = f'cd /v && tar --numeric-owner -xpf /b/{name}' if back else f'cd /v && tar --numeric-owner -cpf /b/{name} .'
    if back:
        make_volume(volume)
    docker('run', '--rm', '--pull', 'never', '--network', 'none', '--user', '0:0', '--entrypoint', 'sh', '-v', f'{volume}:/v', '-v', f'{VAULT}:/b', image, '-c', command)


def rebuild(report):
    paths, world = public_paths(), World()
    drained()
    # Edits made after the last map and graph publication, before the backup.
    changed = dict(world.draft['value'], attributes={'title': 'Recovery drill', 'note': world.mark['DRAFT']+' edited'})
    edited = world.owner.expect(200, 'PUT', f'/api/v1/road-metadata/records/{world.draft["id"]}', changed, headers={'If-Match': world.draft['etag'], 'X-Change-Reason': world.tag+'-edit'})
    world.draft['etag'] = edited['headers']['etag']
    drained()
    image = docker('inspect', '--format', '{{.Image}}', f'{PROJECT}-database-1').strip()
    identity_env = dict(l.split('=', 1) for l in json.loads(docker('inspect', '--format', '{{json .Config.Env}}', f'{PROJECT}-identity-database-1')) if '=' in l)
    user, name = identity_env['POSTGRES_USER'], identity_env['POSTGRES_DB']
    before = world.matrix(world.people())
    validators, t0_events = {k: v['etag'] for k, v in before.items()}, events()
    restore_point, dump = time.time(), dump_maps()
    journal = hourly_journal(dump, image)
    (VAULT/'roles.sql').write_text(docker('exec', f'{PROJECT}-database-1', 'pg_dumpall', '-U', 'maps_bootstrap', '--globals-only'))
    (VAULT/'identity.dump').write_bytes(docker('exec', f'{PROJECT}-identity-database-1', 'pg_dump', '-U', user, '-d', name, '-Fc', binary=True))
    acks = lose(world)
    drained()
    old = {k: v.copy() for k, v in world.people().items()}
    need(not any(a['event_id'] in (VAULT/journal).read_bytes().decode('utf-8', 'replace') for a in acks.values()), 'the backup already holds the later changes')
    for volume in VOLUMES[1:]:
        tar(f'{PROJECT}_{volume}', volume+'.tar', image)
    tar(f'{PROJECT}-routing-inputs', 'routing.tar', image)
    subprocess.run(['tar', '-C', str(RUNTIME.parent), '-cpf', str(VAULT/'runtime.tar'), RUNTIME.name], check=True)
    command = stack.compose_command()
    services = sorted(set(docker('ps', '--filter', f'label=com.docker.compose.project={PROJECT}', '--format', '{{.Label "com.docker.compose.service"}}').split()))

    incident = time.time()
    stages = {}
    stage = lambda key: stages.__setitem__(key, round(time.time()-incident, 1))  # noqa: E731
    subprocess.run([*map(str, command), 'down', '--volumes', '--timeout', '5'], check=True, capture_output=True, timeout=180, env={**os.environ, 'COMPOSE_PROFILES': 'map-data'})
    docker('volume', 'rm', f'{PROJECT}-routing-inputs')
    stack.remove_runtime()
    left = [n for kind in ('container', 'volume', 'network') for n in isolated_stack.review.labelled(kind)]
    need(not left and not RUNTIME.exists(), 'the environment was not lost', left)
    stage('everything_lost')

    subprocess.run(['tar', '-C', str(RUNTIME.parent), '-xpf', str(VAULT/'runtime.tar')], check=True)
    for volume in VOLUMES[1:]:
        tar(f'{PROJECT}_{volume}', volume+'.tar', image, back=True)
    make_volume(f'{PROJECT}_security_journal')  # a new host has none; the journal comes from the backup
    tar(f'{PROJECT}-routing-inputs', 'routing.tar', image, back=True)
    stage('settings_keys_and_map_data')
    # Compose reads the settings again: the same files, now from the copies.
    def up(*services, check=True, env=None, wait_s=150):
        return subprocess.run([*map(str, stack.compose_command()), 'up', '--detach', '--pull', 'never', '--wait', '--wait-timeout', str(wait_s), *services], check=check, capture_output=True,
                              text=True, timeout=wait_s+60, env={**os.environ, 'COMPOSE_PROFILES': 'map-data', **(env or {})})
    up('--no-deps', 'database', 'identity-database', 'identity-cache')
    # A copy that is missing or damaged stops the restore by name, before anything is replaced.
    values = dict(backups=VAULT, writers=' '.join(live.WRITERS), data_writers='spatial routing', version=operate.VERSION_SQL, invalidate=live.INVALIDATE_SQL, left=live.LEFT_SQL)
    absent, damaged = 'maps-20200101T000000Z.dump', 'maps-20200101T000001Z.dump'
    (VAULT/damaged).write_bytes((VAULT/dump).read_bytes()[:-1]+b'x')
    (VAULT/(damaged+'.sha256')).write_text((VAULT/(dump+'.sha256')).read_text().replace(dump, damaged))
    refusals = {name: live.lines(shell(live.RESTORE_SCRIPT, name=name, **values))[1] for name in (absent, damaged)}
    need(refusals == {absent: ['missing_backup'], damaged: ['checksum']}, 'a missing or damaged copy', refusals)
    report['missing_or_damaged_copy'] = dict(refusals, next_action='take the newest earlier backup whose checksum verifies')
    roles = '\n'.join(l for l in (VAULT/'roles.sql').read_text().splitlines() if not re.match(r'(CREATE|ALTER) ROLE maps_bootstrap\b', l))
    docker('exec', '-i', f'{PROJECT}-database-1', 'psql', '-X', '-q', '-v', 'ON_ERROR_STOP=1', '-U', 'maps_bootstrap', '-d', 'postgres', input=roles)
    text = shell(live.RESTORE_SCRIPT, name=dump, backups=VAULT, writers=' '.join(live.WRITERS), data_writers='spatial routing', version=operate.VERSION_SQL,
                 invalidate=live.INVALIDATE_SQL, left=live.LEFT_SQL)
    summary(live.restore_checks(text, dump), 'restore '+','.join(live.lines(text)[1]))
    docker('exec', '-i', f'{PROJECT}-identity-database-1', 'pg_restore', '-U', user, '-d', name, '--clean', '--if-exists', '--exit-on-error', input=(VAULT/'identity.dump').read_bytes(), binary=True)
    report['journal'] = journal_back(journal, 'no')
    stage('databases')

    # Without the journal key the edge must not start, and nothing may answer.
    helper = lambda script: docker('run', '--rm', '--pull', 'never', '--network', 'none', '--user', '0:0', '--entrypoint', 'sh', '-v', f'{PROJECT}_edge_secrets:/v', image, '-c', script)  # noqa: E731
    fenced = {'MAPS_RECOVERY_MODE': 'fenced'}
    up('--no-deps', 'identity')
    helper('mv /v/security-journal-key /v/kept-aside')
    up('--no-deps', 'edge', check=False, env=fenced, wait_s=10)
    logs = ''.join(docker('logs', e, check=False)+subprocess.run(['docker', 'logs', e], capture_output=True, text=True).stderr for e in EDGES)
    running = [e for e in EDGES if docker('inspect', '--format', '{{.State.Running}}', e).strip() == 'true' and 'invalid_recovery_configuration' not in logs]
    need('invalid_recovery_configuration' in logs and not running, 'the edge started without the journal key', logs[-300:])
    report['missing_key'] = dict(blocked=True, cause='invalid_recovery_configuration', next_action='put the security journal key back from the operator secret store; without it use the administrator\'s signed approval (scripts/recovery/reapprove.py)')
    helper('mv /v/kept-aside /v/security-journal-key')
    shell(live.EDGE_SCRIPT, mode='stop')
    stage('missing_key_refused')

    # Without sign-in nobody gets in, and public maps do not depend on it.
    up(*[s for s in services if s != 'identity'], env=fenced, check=False, wait_s=60)
    docker('stop', '--time', '5', f'{PROJECT}-identity-1')
    nobody = Person('nobody')
    nobody.session()
    lost = nobody.request('POST', '/api/v1/maps-session/otp', {'phone_number': world.viewer.phone})
    need(lost['status'] == 503, 'a sign-in code without the sign-in service', lost['status'], lost['code'])
    report['missing_identity'] = dict(sign_in=lost['status'], code=lost['code'], next_action='restore the IdentityService database and its signing key, then start it')
    stage('missing_identity_refused')
    up(*services, env=fenced)
    started = edges_up('fenced')
    report['backup_alone'] = stays_closed(world, paths, old, validators, started)
    stage('fenced_with_the_backup')
    report['reapproval'] = reapproval(world, paths, old, validators, t0_events)
    stage('protected_scopes_open')
    old_sessions_dead(world, old)
    sign_in_again(world)
    public_ok(world, paths)
    answers = current_state(world)
    draft = world.owner.expect(200, 'GET', f'/api/v1/road-metadata/records/{world.draft["id"]}')
    need((world.mark['DRAFT']+' edited').encode() in draft['raw'], 'the newest road note edit is gone')
    journeys(world, world.mark['NEWEST'])
    stage('useful_recovery')
    replayed_once(world)
    edges_up('normal')
    current_state(world)
    public_ok(world, paths)
    rto, rpo = stages['useful_recovery'], round(incident-restore_point, 1)
    need(rto <= OBJECTIVES['rto_s'] and rpo <= OBJECTIVES['rpo_s'], 'recovery objectives', rto, rpo)
    report.update(stages_s=stages, rto_s=rto, data_loss_window_s=rpo, objectives={k: OBJECTIVES[k] for k in ('rto_s', 'rpo_s')}, lost_security_updates=acks, answers=answers,
                  copies={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(VAULT.glob('*')) if p.is_file() and p.suffix in ('.tar', '.dump', '.sql')})


def metrics(container, port, secure):
    """The service's own metrics text; None where the service has no such address (the public file services)."""
    image = docker('inspect', '--format', '{{.Image}}', f'{PROJECT}-gateway-1').strip()  # holds curl
    client = ['--insecure', '--cert', '/p/gateway-client.pem', '--key', '/p/gateway-client-key.pem'] if secure else []
    text = docker('run', '--rm', '--pull', 'never', '--network', f'container:{container}', '--user', '0:0', '-v', f'{RUNTIME}/private:/p:ro', '--entrypoint', 'curl', image,
                  '--silent', '--show-error', '--write-out', '%{http_code}', '--max-time', '10', *client, f'{"https" if secure else "http"}://127.0.0.1:{port}/metrics')
    need(text[-3:] in ('200', '404'), 'metrics address', container, text[-3:])
    return text[:-3] if text[-3:] == '200' else None


def logs(report):
    """Private work and forced failures by three signed-in people, then every container's log and every metric is searched."""
    sys.path.insert(0, str(ROOT/'scripts/security'))
    import telemetry_audit as audit
    world = World()
    owner, viewer, guest = world.owner, world.viewer, world.guest
    lat, lon = '12.9'+str(secrets.randbelow(10**5)).zfill(5)+'7', '77.6'+str(secrets.randbelow(10**5)).zfill(5)+'3'
    near = [[float(lon), float(lat)], [float(lon)+.004, float(lat)], [float(lon)+.004, float(lat)+.004], [float(lon), float(lat)+.004]]
    planted = {**{f'mark_{k}': v for k, v in world.mark.items()}, 'latitude': lat, 'longitude': lon, 'worker_token': world.worker, 'publisher_password': world.publisher['password']}
    for who in (owner, viewer, world.leaver):
        planted[f'phone_{who.name}'], planted[f'csrf_{who.name}'] = who.phone, who.csrf
        planted.update({f'cookie_{who.name}_{n}': v for n, v in enumerate(who.cookies.values())})
    statuses = {}

    def attempt(name, who, *args, **named):
        try:
            statuses[name] = who.request(*args, **named)['status']
        except OSError as lost:
            statuses[name] = type(lost).__name__

    def work(when):
        mark = world.mark['LOSTEDIT']
        area = lambda ring, **more: {'name': mark, 'geometry': {'type': 'Polygon', 'coordinates': [ring]}, 'attributes': {'mark': mark}, 'address': {'formatted': mark}, **more}  # noqa: E731
        attempt(when+'_area', owner, 'POST', '/api/v1/areas', area(near+near[:1]))
        attempt(when+'_area_crossing', owner, 'POST', '/api/v1/areas', area([near[0], near[2], near[1], near[3], near[0]]))
        attempt(when+'_area_unknown_field', owner, 'POST', '/api/v1/areas', area(near+near[:1], secret=mark))
        attempt(when+'_broken_json', owner, 'POST', '/api/v1/areas', raw=f'{{"name":"{mark}","geometry":{{"coordinates":[{lon},{lat}'.encode(), headers={'Content-Type': 'application/json'})
        attempt(when+'_note', owner, 'POST', '/api/v1/metadata/records', {**world.area_note['value'], 'attributes': {'title': mark, 'note': mark}})
        attempt(when+'_note_bad', owner, 'POST', '/api/v1/metadata/records', {**world.area_note['value'], 'subject_id': mark})
        attempt(when+'_other_person', world.leaver, 'PUT', f'/api/v1/areas/{world.area}', area(near+near[:1]), headers={'If-Match': '"1"'})
        attempt(when+'_search', viewer, 'GET', f'/api/v1/search/resources?q={mark}')
        attempt(when+'_export', viewer, 'GET', f'/api/v1/resources/{world.area}/export')
        attempt(when+'_job', viewer, 'POST', f'/api/v1/resource-jobs/{world.waiting}/execute', raw=b'')
        caps = guest.request('GET', '/api/v1/routes/capabilities')['body']
        route = {'locations': [{'lon': float(lon), 'lat': float(lat)}, {'lon': float(lon)+.005, 'lat': float(lat)}], 'profile': 'car', 'exclude_ferries': False,
                 **{k: caps.get(k, '') for k in ('graph_release', 'coverage_snapshot', 'profile_gate')}}
        attempt(when+'_route', owner, 'POST', '/api/v1/routes/directions', route)
        attempt(when+'_route_bad', owner, 'POST', '/api/v1/routes/directions', {**route, 'profile': mark})
        stranger = Person('stranger')
        attempt(when+'_stranger_session', stranger, 'GET', '/api/v1/maps-session/session')
        attempt(when+'_wrong_code', stranger, 'POST', '/api/v1/maps-session/login', {'phone_number': viewer.phone, 'otp': '000000', 'device_info': mark})
        attempt(when+'_authorization', stranger, 'GET', f'/api/v1/areas/{world.area}', headers={'Authorization': 'Bearer '+world.worker})

    work('normal')
    # Failures inside the services: the Maps database, then the sign-in database, stop answering.
    for database in ('database', 'identity-database'):
        docker('stop', '--time', '5', f'{PROJECT}-{database}-1')
        try:
            work('without_'+database.replace('-', '_'))
        finally:
            docker('start', f'{PROJECT}-{database}-1')
            wait(lambda: docker('inspect', '--format', '{{.State.Health.Status}}', f'{PROJECT}-{database}-1').strip() == 'healthy', 90, database)
    wait(lambda: owner.request('GET', f'/api/v1/areas/{world.area}')['status'] == 200, 60, 'service after the failures')
    time.sleep(3)
    report['requests'] = statuses

    # The search must find what is there: the same values, printed on purpose by a container of another project.
    control = f'{PROJECT}-log-control'
    image = docker('inspect', '--format', '{{.Image}}', f'{PROJECT}-database-1').strip()
    lines = ''.join(f'level=INFO value={v}\n' for v in planted.values())
    docker('run', '--name', control, '-i', '--pull', 'never', '--network', 'none', '--label', 'com.docker.compose.project='+control, '--label', 'com.docker.compose.service=control',
           '--entrypoint', 'cat', image, input=lines)
    try:
        found = audit.scan(control, planted)['services']['control']['canaries']
    finally:
        docker('rm', '--force', control)
    need(set(found) == set(planted), 'the search misses planted values', sorted(set(planted)-set(found)))
    result = audit.scan(PROJECT, planted)
    report['log_audit'] = result
    report['planted'] = sorted(planted)
    exposed = {}
    for container in docker('ps', '--filter', f'label=com.docker.compose.project={PROJECT}', '--format', '{{.Names}}').split():
        listen = re.search(r'MAPS_LISTEN_ADDR=\S*:(\d+)', docker('inspect', '--format', '{{range .Config.Env}}{{println .}}{{end}}', container))
        if listen:
            text = metrics(container, listen.group(1), 'edge' in container)
            if text is None:
                exposed[container] = dict(findings=[], planted=[], served=False)
                continue
            findings, labels = audit.metric_findings(text)
            exposed[container] = dict(served=True, findings=findings, labels=labels, planted=sorted(k for k, v in planted.items() if any(f in text for f in audit.canary_forms(v))), lines=len(text.splitlines()))
    report['metrics'] = exposed
    need(result['clean'], 'private data in a log', result['findings'])
    need(sum(v['served'] for v in exposed.values()) == len(EDGES)+2 and not any(v['findings'] or v['planted'] for v in exposed.values()), 'metrics', exposed)


def certificates(report):
    """An expired internal certificate stops its connection and nothing falls back to an unprotected one; internal_ca.sh, the
    deploy's own renewal, issues new certificates from the same authority and service returns."""
    private, names = RUNTIME/'private', ('edge-client', 'edge-server', 'database-server', 'gateway-client')
    openssl = lambda *args: subprocess.run(['openssl', *map(str, args)], check=True, capture_output=True, text=True).stdout.strip()  # noqa: E731
    serial = lambda name: openssl('x509', '-noout', '-serial', '-in', private/f'{name}.pem').split('=')[1]  # noqa: E731
    world, paths = World(), public_paths()
    (private/'ca').mkdir(mode=0o700, exist_ok=True)
    if not (private/'ca/key.pem').exists():
        shutil.copyfile(private/'ca-key.pem', private/'ca/key.pem')
    (private/'store_password').write_text(json.loads(stack.STATE.read_text())['store_password'])

    def apply(*services, healthy):
        """What a deploy does with changed certificates: install them, then start the services that hold them again."""
        base = [*map(str, stack.compose_command()), 'up', '--no-deps', '--force-recreate', '--pull', 'never']
        subprocess.run([*base, '--exit-code-from', 'secrets-init', 'secrets-init'], check=True, capture_output=True, timeout=120)
        subprocess.run([*base, '--detach', '--wait', '--wait-timeout', '120' if healthy else '12', *services], check=healthy, capture_output=True, timeout=200)

    def refused(label):
        answers = {path: world.owner.request('GET', path) for path in (f'/api/v1/areas/{world.area}', '/api/v1/maps-session/session', f'/api/v1/resources/{world.area}/export')}
        need(all(a['status'] >= 500 and not any(m.encode() in a['raw'] for m in world.mark.values()) for a in answers.values()), label+': protected data without a valid certificate', {k: a['status'] for k, a in answers.items()})
        world.guest.expect(200, 'GET', '/')
        # The edge has no unencrypted address: plain HTTP to its port never gives an answer from the service.
        image = docker('inspect', '--format', '{{.Image}}', f'{PROJECT}-gateway-1').strip()
        plain = docker('run', '--rm', '--pull', 'never', '--network', f'container:{EDGES[0]}', '--entrypoint', 'curl', image, '--silent', '--max-time', '5', '--output', '/dev/null',
                       '--write-out', '%{http_code}', 'http://127.0.0.1:8780/api/v1/capabilities', check=False)[-3:]
        if not plain:
            # An edge that cannot verify its database ends at once, so there is no listener to ask.
            state = docker('inspect', '--format', '{{.RestartCount}} {{.State.Status}}', EDGES[0]).split()
            plain = 'edge_not_running' if int(state[0]) or state[1] != 'running' else 'unknown'
        need(plain in ('000', '400', 'edge_not_running'), label+': plain HTTP answered', plain)
        report.setdefault('refused', {})[label] = dict(statuses=[a['status'] for a in answers.values()], plain_http_to_edge=plain)

    before, authority = {n: serial(n) for n in names}, serial('ca')
    kept = {n: (private/f'{n}.pem').read_bytes() for n in names}
    for name, services in (('edge-server', ('edge', 'gateway')), ('database-server', ('database', 'edge'))):
        openssl('x509', '-req', '-in', private/f'{name}.csr', '-CA', private/'ca.pem', '-CAkey', private/'ca/key.pem', '-set_serial', '0x'+secrets.token_hex(12), '-extfile', private/f'{name}.ext',
                '-not_before', '20260101000000Z', '-not_after', '20260201000000Z', '-out', private/f'{name}.pem')
        apply(*services, healthy=False)
        refused(name+'_expired')
        if name == 'edge-server':
            (private/f'{name}.pem').write_bytes(kept[name])
            apply(*services, healthy=True)
            wait(lambda: world.owner.request('GET', f'/api/v1/areas/{world.area}')['status'] == 200, 60, 'service with the valid certificate back')
    renew = lambda: subprocess.run(['/bin/sh', ROOT/'scripts/deploy/internal_ca.sh', private, '10', '5', '3650'], check=True, capture_output=True, text=True).stdout.strip()  # noqa: E731
    started = time.time()
    need(renew() == 'renewed', 'renewal issued nothing')
    after = {n: serial(n) for n in names}
    need(all(after[n] != before[n] for n in names) and serial('ca') == authority, 'serials', before, after)
    need(renew() == '', 'a second renewal issued again')
    apply('database', healthy=True)
    apply('edge', 'gateway', healthy=True)
    wait(lambda: world.owner.request('GET', f'/api/v1/areas/{world.area}')['status'] == 200, 90, 'service after renewal')
    report['renewal'] = dict(old_serials=before, new_serials=after, authority_serial=authority, not_after={n: openssl('x509', '-noout', '-enddate', '-in', private/f'{n}.pem').split('=')[1] for n in names},
                             service_back_s=round(time.time()-started, 1))
    public_ok(world, paths)
    journeys(world, world.mark['NEWEST'])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('drill', choices=['fence', 'rebuild', 'logs', 'certificates'])
    args = parser.parse_args()
    if not (RUNTIME/'recovery-stack.json').is_file():
        raise SystemExit('start the stack first: python3 scripts/recovery/isolated_stack.py up')
    VAULT.mkdir(mode=0o700, parents=True, exist_ok=True)
    run, started = time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()), time.time()
    receipt = json.loads((RUNTIME/'recovery-stack.json').read_text())
    report = dict(run=run, drill=args.drill, isolated=True, synthetic_records=True, maps_commit=receipt['maps_commit'], images=receipt['images'], java=receipt['java'],
                  tools={p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ('scripts/recovery/isolated_drill.py', 'scripts/recovery/staging_restore.py', 'scripts/recovery/reapprove.py')})
    try:
        {'fence': fence, 'rebuild': rebuild, 'logs': logs, 'certificates': certificates}[args.drill](report)
        report['passed'] = True
    except Failed as failure:
        report.update(passed=False, failure=str(failure))
    report['sign_ins_tried_again'] = Person.refused_sign_ins
    report['waited_for_limits_s'] = Person.waited_s
    report['elapsed_s'] = round(time.time()-started, 1)
    folder = ROOT/'evidence/P15/isolated-recovery'/f'{run}-{args.drill}'
    folder.mkdir(parents=True)
    (folder/'receipt.json').write_text(json.dumps(report, indent=1, sort_keys=True)+'\n')
    if report['passed']:
        shutil.rmtree(VAULT)  # copies of fixture data and throwaway keys
    print(json.dumps({k: report.get(k) for k in ('drill', 'passed', 'failure', 'elapsed_s', 'timeline', 'variant_b', 'variant_a', 'stages_s')}, indent=1))
    print(folder.relative_to(ROOT)/'receipt.json')
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
