"""The VM side of the staging recovery drill (P15-T031, XC-T020, P15-T011, P15-T030). Runs as root on the VM's host
python3 (3.10, standard library only) beside load_users_vm.py, whose sign-in and HTTPS client it reuses:

    python3 drill_vm.py <seed|revoke|matrix> <base64 JSON config> [--fresh]

  seed    owner signs in, creates an area carrying a random canary, grants the viewer read+export; the viewer must read
          it (T0). Sessions and ids go to the drill state folder (0700).
  revoke  owner revokes the viewer's grant and the acknowledgement is timed (T1, the lost security update); the viewer
          must then be refused.
  matrix  probes every protected path with the stored pre-loss sessions (or, with --fresh, newly signed-in sessions),
          the public immutable paths anonymously, and the viewer's session view.

Each command prints exactly one JSON line. It never holds a phone number, OTP, cookie, CSRF token or raw subject; a
response is reduced to its status, its error code, whether any canary appears and whether it carried an ETag.
"""
import base64
import json
import os
import secrets
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import load_users_vm as vm  # noqa: E402

POLYGON = {'type': 'Polygon', 'coordinates': [[[77.6, 12.974], [77.606, 12.974], [77.606, 12.98], [77.6, 12.98], [77.6, 12.974]]]}
FENCED = 'RECOVERY_SECURITY_FENCED'


def protected_paths(area, tag):
    """(actor, path) for every protected probe. Search names the canary's tag, so a stale index shows as a leak."""
    return {
        'viewer_area': ('viewer', '/api/v1/areas/' + area), 'viewer_export': ('viewer', '/api/v1/resources/%s/export' % area),
        'owner_area': ('owner', '/api/v1/areas/' + area), 'owner_export': ('owner', '/api/v1/resources/%s/export' % area),
        'viewer_search': ('viewer', '/api/v1/search/resources?q=' + tag), 'owner_search': ('owner', '/api/v1/search/resources?q=' + tag),
    }


def reduce(status, headers, raw, canaries):
    body = vm.json_body(raw)
    text = raw.decode('utf-8', 'replace')
    # Maps errors are {"error": {"code": ...}} (internal/platform/httpapi ErrorEnvelope).
    error = body.get('error') if isinstance(body, dict) else None
    return dict(status=status, code=error.get('code') if isinstance(error, dict) else None,
                leaks=any(c in text for c in canaries), etag='etag' in headers)


def signed_in(edge, config, user, steps, now=time.time):
    """A full sign-in through load_users' own state: it spends the shared per-client sign-in budget, and it registers
    the subject in load_users' registry, so `load_users.py cleanup` removes the drill's data."""
    shared = vm.State(config['state_dir'])
    history = shared.read('sign-ins.json', [])
    if not vm.sign_ins_allowed(history, now(), 1):
        raise vm.Failure('sign_in_budget')
    history.append(now())
    shared.write('sign-ins.json', [t for t in history if now() - t < vm.SIGN_IN_WINDOW_S])
    session = vm.sign_in(edge, config, user, steps)
    registry = shared.read('subjects.json', {})
    if registry.get(str(user), session.subject) != session.subject:
        raise vm.Failure('subject_changed')
    registry[str(user)] = session.subject
    shared.write('subjects.json', registry)
    return session


def session_of(stored):
    return vm.Session(stored['user'], vm.Cookies(stored['cookies']), stored['csrf'], stored['subject'], stored['expires_at'])


def mutate(edge, config, session, method, path, body):
    headers = {'Origin': config['origin'], 'X-CSRF-Token': session.csrf, 'Idempotency-Key': secrets.token_hex(16)}
    started = time.time()
    status, got, raw = edge.maps(method, path, session.cookies, headers, body)
    return status, got, vm.json_body(raw) or {}, started, time.time()


def seed(edge, config, state):
    steps = []
    owner, viewer = signed_in(edge, config, config['owner'], steps), signed_in(edge, config, config['viewer'], steps)
    tag = 'P15DRILL-' + secrets.token_hex(6)
    canary = tag + '-AREA'
    status, got, body, _, _ = mutate(edge, config, owner, 'POST', '/api/v1/areas', {'name': tag, 'geometry': POLYGON, 'attributes': {'canary': canary}})
    if status != 200 or not vm.UUID.match(str(body.get('id'))):
        raise vm.Failure('area_create_%d' % status)
    area = body['id']
    status, _, body, _, _ = mutate(edge, config, owner, 'POST', '/api/v1/resource-grants/area/' + area,
                                   {'action': 'grant', 'subject': viewer.subject, 'revision': body.get('revision'), 'permissions': ['read', 'export']})
    if status != 200:
        raise vm.Failure('grant_%d' % status)
    status, _, _ = edge.maps('GET', '/api/v1/areas/' + area, viewer.cookies)
    if status != 200:
        raise vm.Failure('viewer_t0_read_%d' % status)
    state.write('drill.json', dict(area=area, tag=tag, canaries=[canary], owner=owner.stored(), viewer=viewer.stored(), seeded_at=time.time()))
    return dict(area=area, tag=tag, seeded_at=time.time(), steps=[s for s, _ in steps])


def revoke(edge, config, state):
    drill = state.read('drill.json', None)
    if drill is None:
        raise vm.Failure('not_seeded')
    owner, viewer = session_of(drill['owner']), session_of(drill['viewer'])
    status, _, raw = edge.maps('GET', '/api/v1/areas/' + drill['area'], owner.cookies)
    revision = (vm.json_body(raw) or {}).get('revision') if status == 200 else None
    if revision is None:
        raise vm.Failure('owner_read_%d' % status)
    status, _, body, started, answered = mutate(edge, config, owner, 'POST', '/api/v1/resource-grants/area/' + drill['area'],
                                                {'action': 'revoke', 'subject': viewer.subject, 'revision': revision})
    if status != 200 or not body.get('event_id'):
        raise vm.Failure('revoke_%d' % status)
    after, _, _ = edge.maps('GET', '/api/v1/areas/' + drill['area'], viewer.cookies)
    acknowledged = dict(kind='grant_revoke', event_id=body['event_id'], epoch=body.get('epoch'), request_started_at=started, acknowledged_at=answered)
    drill['acknowledged'] = drill.get('acknowledged', []) + [acknowledged]
    state.write('drill.json', drill)
    return dict(acknowledged=acknowledged, viewer_after_revoke=after)


def matrix(edge, config, state, fresh=False):
    drill = state.read('drill.json', None)
    if drill is None:
        raise vm.Failure('not_seeded')
    sessions = {'owner': session_of(drill['owner']), 'viewer': session_of(drill['viewer'])}
    steps = []
    if fresh:
        sessions = {role: signed_in(edge, config, config[role], steps) for role in ('owner', 'viewer')}
    out = {}
    for name, (role, path) in protected_paths(drill['area'], drill['tag']).items():
        status, headers, raw = edge.maps('GET', path, sessions[role].cookies)
        out[name] = reduce(status, headers, raw, drill['canaries'] + [drill['area']])
    for name, path in config['public_paths'].items():
        status, headers, raw = edge.maps('GET', path, vm.Cookies())
        out['public_' + name] = dict(status=status, bytes=len(raw))
    view = vm.current(edge, sessions['viewer'])
    authenticated, subject = view['authenticated'], view['subject']
    out['viewer_session'] = dict(authenticated=authenticated, same_subject=subject == drill['viewer']['subject'])
    return dict(at=time.time(), fresh=fresh, probes=out)


def main(argv):
    command, config = argv[1], json.loads(base64.b64decode(argv[2]))
    edge, state = vm.Edge(config), vm.State(config['drill_state_dir'])
    forbidden = [vm.phone(config['owner']), vm.phone(config['viewer'])]
    try:
        if command == 'seed':
            payload = seed(edge, config, state)
        elif command == 'revoke':
            payload = revoke(edge, config, state)
        elif command == 'matrix':
            payload = matrix(edge, config, state, '--fresh' in argv[3:])
        else:
            raise vm.Failure('unknown_command')
    except vm.Failure as failure:
        vm.emit(dict(command=command, error_kind=failure.kind), forbidden)
        return 1
    vm.emit(dict(payload, command=command), forbidden)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
