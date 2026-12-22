"""Requests sent on the VM to the proxy itself, past Cloudflare (which caches public tiles since 22 December 2026).

Each request goes to Caddy on loopback with the public hostname's SNI, so TLS, Caddy, the gateway policy and the backends
are on the path but Cloudflare and the operator's network are not. Caddy serves a Cloudflare Origin CA certificate, which
public trust does not cover: the probe trusts exactly the certificate origin_certificate.py installed (stack.py
origin_strict proves it is the served one), with the host name still checked.
"""
import base64
import json

PORT = 443
# The start of every probe program: `spec` from script(), and Loopback(host), an HTTPS connection to the VM's own proxy.
CLIENT = r'''
import base64, json, socket, ssl, sys, http.client
spec = json.loads(base64.b64decode(sys.argv[1]))
host = spec['host']
context = ssl.create_default_context(cafile=spec['origin_certificate'])
context.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN
class Loopback(http.client.HTTPSConnection):
    def connect(self):
        self.sock = context.wrap_socket(socket.create_connection(('127.0.0.1', spec['port']), timeout=self.timeout), server_hostname=host)
'''
# Reads spec['paths'] in order and prints one `tile=<json>` line each: path, status, SHA-256 of the decoded body, error
# class. It stops at the first answer that is not 200, so an unavailable server fails in one timeout, not one per tile.
TILES = CLIENT + r'''
import gzip, hashlib
for path in spec['paths']:
    status, digest, error = 0, None, None
    try:
        connection = Loopback(host, timeout=20)
        connection.request('GET', path, headers={'Host': host, 'Accept-Encoding': 'gzip', 'User-Agent': 'maps-stack-verify/1'})
        response = connection.getresponse()
        body, status = response.read(), response.status
        connection.close()
        digest = hashlib.sha256(gzip.decompress(body) if response.getheader('Content-Encoding') == 'gzip' else body).hexdigest()
    except Exception as failure:  # the class name only; never the message, which can carry addresses
        error = type(failure).__name__
    print('tile=' + json.dumps([path, status, digest, error]))
    if status != 200 or error:
        break
'''


def script(program, host, certificate, **spec):
    """The shell script that runs a probe program on the VM (as root: it reads the installed origin certificate)."""
    spec = dict(spec, host=host, origin_certificate=certificate, port=PORT)
    return "python3 - '" + base64.b64encode(json.dumps(spec).encode()).decode() + "' <<'PY'\n" + program + "\nPY\n"


def tile_failure(output, expected):
    """None when the VM answered every tile of `expected` (path -> decoded SHA-256) with exactly those bytes, else a finite kind."""
    rows = [json.loads(line.split('=', 1)[1]) for line in output.splitlines() if line.startswith('tile=')]
    for path, status, digest, error in rows:
        if error or status != 200:
            return error or f'http_{status}'
        if digest != expected.get(path):
            return 'tile_bytes_differ'
    return None if expected and {row[0] for row in rows} == set(expected) else 'tiles_missing'
