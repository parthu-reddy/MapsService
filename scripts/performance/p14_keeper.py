"""P14-T005 session keeper: runs beside the generator inside each shard container (p14_oracle.py, D20).

    python3 p14_keeper.py <keeper config JSON file>

It keeps the shard's own load users signed in for the generator, through load_users_vm.sign_in_all (keep, then sign_in
when due), every `interval_seconds`, and writes their sessions to state_dir/sessions.json, which the generator re-reads.
The shard container is its own client of Caddy (config['connect'] is the proxy service), so its sign-ins spend that
client's gateway budget, not the VM loopback's (D5).

D15: sessions report the 5-minute idle expiry and domain requests do not extend it. sign_in_all is called with its clock
two intervals ahead, so keep() refreshes the idle clock through /maps-session/activity at most 175 s after the last
activity or sign-in (keep acts 120 s before the reported expiry: 300 - 120 - 30 = 150 s, plus up to one interval to the
next pass and two answers of up to 5 s each), and signs in again before the 15-minute absolute expiry. D20.

stdout is the shard's session population, one JSON line per event, all through load_users_vm.emit, which replaces any
line holding a phone number, cookie, CSRF token or raw subject with `secret_in_output`:
  {"population": "session", "t": epoch, "endpoint": "session_read|activity|otp|login|dev_otp_lookup|other", "status": ..., "elapsed_ms": ...,
   "refusal_code": a refused request's own code, null when the answer names none; only on status 400 and above}
  {"population": "keeper", "t": epoch, "pass": n, "users": [sign_in_all rows: subject_hash, reused, steps...], "error_kind": ...}
Never a path with a query, a header or a body.
"""
import json
import os
import re
import signal
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import load_users_vm as vm  # noqa: E402

ENDPOINTS = {'/api/v1/maps-session/session': 'session_read', '/api/v1/maps-session/activity': 'activity',
             '/api/v1/maps-session/otp': 'otp', '/api/v1/maps-session/login': 'login'}


# A refusal names itself in one of two bodies: the proxy's, gateway's and services' {"error": {"code": ...}} or the edge's
# session handler's {"code": ...}. Only a code of this shape is recorded, never other text from an answer.
REFUSAL_CODE = re.compile(r'[A-Z][A-Z_]{1,39}')


def refusal_code(raw):
    """The finite code of a refused answer, or None. It tells which hop refused: PROXY_SESSION_BUSY is the front door."""
    body = vm.json_body(raw)
    if not isinstance(body, dict):
        return None
    code = body['error'].get('code') if isinstance(body.get('error'), dict) else body.get('code')
    return code if isinstance(code, str) and REFUSAL_CODE.fullmatch(code) else None


class Counted:
    """An edge (load_users_vm.Edge on the VM) that records each request as one session-population row: endpoint name,
    status, elapsed time and, when refused, the refusal's code."""
    def __init__(self, edge, record):
        self.edge, self.record = edge, record

    def maps(self, method, path, cookies, headers=None, body=None):
        started, status, raw = time.monotonic(), None, b''
        try:
            status, got, raw = self.edge.maps(method, path, cookies, headers, body)
            return status, got, raw
        finally:
            row = dict(endpoint=ENDPOINTS.get(path, 'other'), status=status, elapsed_ms=round((time.monotonic() - started) * 1000, 1))
            if status is not None and status >= 400:
                row['refusal_code'] = refusal_code(raw)
            self.record(row)

    def dev_otp(self, number):
        started, status = time.monotonic(), None
        try:
            status, raw = self.edge.dev_otp(number)
            return status, raw
        finally:
            self.record(dict(endpoint='dev_otp_lookup', status=status, elapsed_ms=round((time.monotonic() - started) * 1000, 1)))


def main(argv, edge_factory=vm.Edge, clock=time.time, sleep=time.sleep):
    with open(argv[0]) as file:
        config = json.load(file)
    state = vm.State(config['state_dir'])
    stopping = []
    signal.signal(signal.SIGTERM, lambda *_: stopping.append(True))

    def emit(payload):
        vm.emit(dict(t=round(clock(), 3), **payload), vm.forbidden(config, state))
    with open(config['subjects_file']) as file:
        registry = json.load(file)
    if sorted(registry) != sorted(str(u) for u in config['users']):
        emit(dict(population='keeper', event='start', error_kind='registry_mismatch'))
        return 1
    state.write('subjects.json', registry)
    interval, deadline = config['interval_seconds'], clock() + config['max_seconds']
    edge = Counted(edge_factory(config), lambda row: emit(dict(population='session', **row)))
    passes = 0
    while not stopping and clock() < deadline:
        began = clock()
        try:
            # Two intervals ahead: a refresh judged not yet due waits one interval for the next pass, and that pass's
            # /session read and /activity call can each take the generator's 5 s timeout (run 20261214T062717Z: 185.3 s
            # between refreshes with one interval). So activity lands at most 150 + 15 + 2 x 5 = 175 s after the last.
            _, rows = vm.sign_in_all(edge, config, state, now=lambda: clock() + 2 * interval)
            emit(dict(population='keeper', **{'pass': passes}, users=rows, error_kind=None))
        except vm.Failure as failure:
            emit(dict(population='keeper', **{'pass': passes}, error_kind=failure.kind))
        except Exception as failure:  # a finite class name only, never the message
            emit(dict(population='keeper', **{'pass': passes}, error_kind='unexpected_' + type(failure).__name__))
        passes += 1
        while not stopping and clock() < min(began + interval, deadline):
            sleep(0.25)
    emit(dict(population='keeper', event='stopped', passes=passes, error_kind=None))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
