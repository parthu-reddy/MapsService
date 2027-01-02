"""Signs a test person in to Maps as the page does: with a code in the app, then with a pass from the app.

Maps reads no code of its own. The person signs in at labouffe.in, the browser keeps that in a cookie, and the page of Maps
asks there for a pass that is good for one sign-in (docs of the Food Delivery workspace: OneSignIn_2027-01-01). Every tool of
this repository that needs a signed-in person uses this module; tests/e2e/maps-live/app-sign-in.ts is the same for Playwright.

Standard library only and Python 3.10, because load_users.py uploads it to the Maps server beside load_users_vm.py.

`send(method, path, headers, body)` talks to the app and returns (status, [(header, value)], bytes). Nothing here prints or
logs, and an error never carries a value from a request or an answer.
"""
import json
import re

APP = 'https://labouffe.in'
COOKIE = '__Host-labouffe-session'
OTP, SESSION, PASS = '/api/v1/auth/otp', '/api/v1/auth/session', '/api/v1/auth/maps-pass'


class Refused(Exception):
    """The step that failed and its status: `code_429`, `session_401`, `session_limit_foreign`, `pass_nobody`."""
    @property
    def kind(self):
        return str(self)


def _data(raw):
    """`data` of the app's answer, which always comes as {success, message, data}."""
    try:
        value = json.loads(raw)
    except ValueError:
        return {}
    value = value.get('data') if isinstance(value, dict) else None
    return value if isinstance(value, dict) else {}


def _cookie(headers):
    for name, line in headers:
        if name.lower() == 'set-cookie':
            key, _, value = line.split(';', 1)[0].partition('=')
            if key == COOKIE and value:
                return value
    return ''


def sign_in(send, phone, read_code, device='Maps test tool', ours=lambda session: False, step=lambda name, status: None):
    """The app's sign-in cookie for `phone`. When the person already has as many sessions as allowed, one for which `ours`
    says yes is replaced; without one the sign-in is refused, so a tool never signs a person out."""
    headers = {'Origin': APP}
    status, _, _ = send('POST', OTP, headers, {'phoneNumber': phone})
    step('code', status)
    if status != 200:
        raise Refused(f'code_{status}')
    code = read_code(phone)
    if not re.fullmatch(r'[0-9]{6}', code or ''):
        raise Refused('code_missing')
    wanted = {'phoneNumber': phone, 'otp': code, 'deviceInfo': device, 'os': 'test', 'browser': 'tool'}
    status, got, raw = send('POST', SESSION, headers, wanted)
    step('session', status)
    if status == 409:
        active = _data(raw).get('activeSessions')
        mine = next((s['sessionId'] for s in (active if isinstance(active, list) else []) if ours(s)), None)
        if mine is None:
            raise Refused('session_limit_foreign')
        status, got, _ = send('POST', SESSION, headers, {**wanted, 'replaceSessionId': mine})
        step('session_replace', status)
    cookie = _cookie(got)
    if status != 200 or not cookie:
        raise Refused(f'session_{status}')
    return cookie


def maps_pass(send, cookie, origin, challenge, step=lambda name, status: None):
    """A pass for the person of `cookie`. origin: the address of Maps. challenge: from GET /api/v1/maps-session/session."""
    status, _, raw = send('POST', PASS, {'Origin': origin, 'Cookie': f'{COOKIE}={cookie}'}, {'challenge': challenge})
    step('pass', status)
    value = _data(raw)
    if status != 200:
        raise Refused(f'pass_{status}')
    if value.get('signedIn') is not True or not isinstance(value.get('pass'), str):
        raise Refused('pass_nobody')
    return value['pass']
