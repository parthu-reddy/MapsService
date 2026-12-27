#!/usr/bin/env python3
"""The national release address of an owned review stack, answered by that stack's own services.

The browser app offers place search only while a national release is attached, and saved routes, area comparison and
analysis only while none is (apps/web/src/map/Workspace.tsx). The real release service (internal/nationalrelease) needs the
national data set, which a workstation does not hold. This fixture holds no answers: it publishes one synthetic release
set and forwards each of the set's search, postal and graph requests to the stack's real spatial and routing services, so
a journey can cross both modes. It never stands for national data, coverage or the national service itself.

Detached (the state it starts in) it publishes nothing and answers 404. `docker exec` creates or removes the marker file.
"""
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE = '/api/v1/release/'
ATTACHED = Path('/state/attached')
RELEASE = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
SET = f'{BASE}v1/sets/{RELEASE}/'
SPATIAL, ROUTING = 'http://spatial:8781', 'http://routing:8782'
BODY_LIMIT, ANSWER_LIMIT = 65536, 4 << 20
# Exactly the service paths ApiGateway admits for a release set (MapsRoutes.java), and the product address behind each.
FORWARDS = [
    ('GET', re.compile(r'search/(search|reverse|places|features/osm:(?:node|way|relation):[1-9][0-9]{0,18})'), SPATIAL+'/api/v1/'),
    ('GET', re.compile(r'postal/([0-9]{6}(?:/(?:geometry|neighbors))?|at-point)'), SPATIAL+'/api/v1/countries/IN/postal-codes/'),
    ('GET', re.compile(r'graph/(capabilities)'), ROUTING+'/api/v1/routes/'),
    ('POST', re.compile(r'graph/(directions)'), ROUTING+'/api/v1/routes/'),
]


def context(now):
    return {'contract': 1, 'release': RELEASE, 'synthetic': True,
            'expires_at_utc': (now+timedelta(hours=1)).isoformat().replace('+00:00', 'Z'),
            'services': {name: f'{SET}{name}/' for name in ('graph', 'tiles', 'search', 'postal')}}


def bootstrap(now, route_capabilities):
    """The one document the browser reads before it builds the map (ReleaseBootstrap)."""
    def feature(available):
        return {'available': available, 'reason': 'RELEASE_ACTIVE' if available else 'DATA_RELEASE_UNAVAILABLE'}
    return {'version': 1, 'base': BASE, 'context': context(now), 'route_capabilities': route_capabilities,
            'search_options': {'version': 1, 'production_admitted': False, 'scope': 'regional_development',
                               'postal_boundaries': 'selected_original_source_development'},
            'attribution': {'version': 1, 'notices': [{'services': ['graph', 'search', 'postal'], 'source_sha256': RELEASE,
                                                       'text': 'Owned synthetic review data; not a national release.'}]},
            'assets': None,
            'features': {name: feature(name not in ('editing', 'terrain'))
                         for name in ('map', 'postal', 'routing', 'editing', 'search', 'terrain')},
            'suggest': feature(False)}


def upstream(method, path):
    """The product address a set request is forwarded to, or None when the set does not serve it."""
    if not path.startswith(SET):
        return None
    for allowed, pattern, base in FORWARDS:
        match = pattern.fullmatch(path[len(SET):])
        if match and method == allowed:
            return base+match.group(1)
    return None


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def answer(self, status, body, content_type='application/json', pinned=False):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        if pinned:
            self.send_header('X-Maps-Release', RELEASE)
            self.send_header('X-Maps-Contract', '1')
        self.end_headers()
        self.wfile.write(body)

    def document(self, status, value, pinned=False):
        self.answer(status, json.dumps(value).encode(), pinned=pinned)

    def forward(self, method, url, query, body):
        started = time.monotonic()
        request = urllib.request.Request(url+('?'+query if query else ''), data=body, method=method,
                                         headers={'Accept': 'application/json', **({'Content-Type': 'application/json'} if body is not None else {})})
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                self.answer(response.status, response.read(ANSWER_LIMIT), response.headers.get('Content-Type', 'application/json'), True)
        except urllib.error.HTTPError as refused:
            self.answer(refused.code, refused.read(ANSWER_LIMIT), refused.headers.get('Content-Type', 'application/json'), True)
        except OSError as failure:
            print(json.dumps({'operation': 'review_release', 'stage': 'upstream', 'cause': type(failure).__name__,
                              'elapsed_ms': round((time.monotonic()-started)*1000)}), file=sys.stderr, flush=True)
            self.document(502, {'error': {'code': 'RELEASE_UNAVAILABLE'}}, True)

    def startup(self):
        # The capabilities are the routing service's own, as the release server takes them from its set.
        started = time.monotonic()
        try:
            with urllib.request.urlopen(upstream('GET', SET+'graph/capabilities'), timeout=20) as response:
                capabilities = json.loads(response.read(ANSWER_LIMIT))
        except (OSError, ValueError) as failure:
            print(json.dumps({'operation': 'review_release', 'stage': 'bootstrap', 'cause': type(failure).__name__,
                              'elapsed_ms': round((time.monotonic()-started)*1000)}), file=sys.stderr, flush=True)
            return self.document(503, {'code': 'RELEASE_UNAVAILABLE'})
        self.document(200, bootstrap(datetime.now(timezone.utc), capabilities))

    def handle_request(self, method):
        path, _, query = self.path.partition('?')
        length = self.headers.get('Content-Length') or '0'
        if not length.isdigit() or int(length) > BODY_LIMIT or self.headers.get('Transfer-Encoding'):
            self.close_connection = True
            return self.document(413, {'error': {'code': 'REQUEST_TOO_LARGE'}})
        body = self.rfile.read(int(length)) if method == 'POST' else None
        if path == '/healthz':
            return self.document(200, {'status': 'ok'})
        if not ATTACHED.exists():
            return self.document(404, {'error': {'code': 'NOT_FOUND'}})
        if path == '/status':
            return self.document(200, {'release': RELEASE, 'services': {'graph': True, 'search': True, 'postal': True}})
        if method == 'GET' and not query and path == BASE+'v1/context':
            return self.document(200, context(datetime.now(timezone.utc)))
        if method == 'GET' and not query and path == BASE+'bootstrap':
            return self.startup()
        target = upstream(method, path)
        return self.forward(method, target, query, body) if target else self.document(404, {'error': {'code': 'NOT_FOUND'}}, True)

    def do_GET(self):
        self.handle_request('GET')

    def do_POST(self):
        self.handle_request('POST')

    def log_message(self, *_):
        """Queries and coordinates stay out of the container log."""


if __name__ == '__main__':
    ThreadingHTTPServer(('0.0.0.0', 8794), Handler).serve_forever()
