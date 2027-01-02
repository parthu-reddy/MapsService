"""Front-door admission in the proxy's Caddyfiles (P14-T006 front-door-admission, Phase 2 validation.md).

The Caddyfiles are parsed into blocks, not grepped. The bounds are checked against the 1x in-flight peaks re-derived
from the response rows of P14-T005's run of record and P14-T006's rerun when that evidence is present locally, else
against the peaks README.md records (the test says which it used)."""
import gzip, json, os, re, shutil, subprocess, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CADDYFILES = (ROOT/'deploy/Caddyfile.cloudflare', ROOT/'deploy/Caddyfile.production.example')
RUNS = {'P14-T005': (ROOT/'evidence/P14/P14-T005/generator-runs/20261215T104510Z', 'rated', None),
        'P14-T006': (ROOT/'evidence/P14/P14-T006/generator-runs/20261218T045916Z', 'stress', {0, 1})}
# README.md's recorded 1x peaks (tiles, dynamic) and the rerun's hold capacity in tiles a second.
RECORDED_PEAKS = {'P14-T005': (48, 8), 'P14-T006': (57, 9)}
# README.md's recorded peaks of session requests in flight over four P14-T006 runs: at 1x and in the overload steps.
SESSION_PEAK_1X, SESSION_PEAK_OVERLOAD = 8, 11
SESSION_RUNS = ROOT/'evidence/P14/P14-T006/generator-runs'
HOLD_TILES_PER_S = 256.3
MARGIN, WAIT_BOUND_S = 1.6, 1.0
CODES = {'tiles': 'PROXY_TILE_BUSY', 'session': 'PROXY_SESSION_BUSY', 'api': 'PROXY_API_BUSY'}


def blocks(text):
    """Nested (head, children) blocks from Caddyfile text: one line per directive, braces close blocks."""
    root, stack = [], []
    current = root
    for raw in text.splitlines():
        line = raw.split('#', 1)[0].strip() if not raw.strip().startswith('#') else ''
        if not line:
            continue
        if line == '}':
            current = stack.pop()
            continue
        if line.endswith('{'):
            node = (line[:-1].strip(), [])
            current.append(node)
            stack.append(current)
            current = node[1]
        else:
            current.append((line, None))
    assert not stack, 'unbalanced braces'
    return root


def find(nodes, predicate):
    for head, children in nodes:
        if predicate(head):
            yield head, children
        if children:
            yield from find(children, predicate)


def admission(text):
    site = next(children for head, children in blocks(text) if head.startswith(('https://', '{$MAPS_PUBLIC_HOST}')))
    # A one-line matcher is its words; a block matcher is the list of its lines, all of which must hold.
    matchers = {head.split()[0]: head.split(None, 2)[1:] if children is None else [line for line, _ in children]
                for head, children in site if head.startswith('@')}
    handle = next(children for head, children in site if head == 'handle @gateway')
    return site, matchers, handle


def peaks(folder, prefix, steps):
    events = []
    for path in sorted(folder.glob(f'{prefix}-*-responses.jsonl.gz')):
        with gzip.open(path, 'rt') as rows:
            for line in rows:
                r = json.loads(line)
                if r.get('unsent') or 'elapsed_ms' not in r or (steps is not None and r.get('step') not in steps):
                    continue
                start, tile = r['scheduled_ms'] + r.get('dispatch_lag_ms', 0), r['endpoint'] == 'map'
                events += [(start, 1, tile), (start + r['elapsed_ms'], -1, tile)]
    events.sort()
    current, peak = [0, 0], [0, 0]
    for _, delta, tile in events:
        current[tile] += delta
        peak[tile] = max(peak[tile], current[tile])
    return peak[1], peak[0]


def session_peaks(files, start):
    """(1x, overload) peaks of session requests in flight, from the keepers' logs. The steps are the frozen plan's: 1x until 330 s
    and after the recovery budget at 870 s, overload from 330 to 750 s after the start."""
    events = []
    for path in files:
        for line in path.read_text().splitlines():
            r = json.loads(line) if line.startswith('{') else {}
            if r.get('population') == 'session' and r['endpoint'] not in ('dev_otp_lookup', 'app_code', 'app_session', 'app_pass'):  # those go to labouffe.in
                events += [(r['t'] - r['elapsed_ms'] / 1000 - start, 1), (r['t'] - start, -1)]
    events.sort()
    current, quiet, overload = 0, 0, 0
    for at, delta in events:
        current += delta
        if 330 <= at <= 750:
            overload = max(overload, current)
        elif 0 < at < 330 or at > 870:
            quiet = max(quiet, current)
    return quiet, overload


class ProxyAdmission(unittest.TestCase):
    def setUp(self):
        self.parsed = {path.name: admission(path.read_text()) for path in CADDYFILES}

    def test_every_gateway_request_is_in_exactly_one_class_ahead_of_the_gateway(self):
        for name, (site, matchers, handle) in self.parsed.items():
            with self.subTest(name):
                self.assertEqual([head for head, _ in handle], ['route'], 'admission runs inside one route block')
                route = handle[0][1]
                heads = [head.split() for head, _ in route]
                self.assertEqual([h[:3] for h in heads[:3]], [['maps_admission', '@tiles', 'tiles'], ['maps_admission', '@session', 'session'],
                                                              ['maps_admission', '@api', 'api']])
                self.assertEqual(heads[3][0], 'reverse_proxy', 'admission comes before reverse_proxy')
                gateway = re.compile(next(children for head, children in site if head == '@gateway')[0][0].split(None, 1)[1])
                tiles = re.compile(matchers['@tiles'][1]) if matchers['@tiles'][0] == 'path_regexp' else None
                self.assertIsNotNone(tiles)
                self.assertEqual(matchers['@session'], ['path', '/api/v1/maps-session/*'])
                self.assertEqual(matchers['@api'], ['path /api/*', 'not path /api/v1/maps-session/*'], 'api is everything else under /api/')
                session = lambda p: p.startswith('/api/v1/maps-session/')
                api = lambda p: p.startswith('/api/') and not session(p)
                h = 'a' * 64
                for path in ('/api/v1/areas', '/api/v1/maps-session/session', '/api/v1/maps-session/login', '/api/v1/maps-sessions', '/api/v1/routes/calculate', '/terrain/12/1/2.webp', f'/public/{h}/tiles/1/2/3.mvt',
                             f'/public/{h}/basemap.json', f'/assets/{h}/basemap.pmtiles', f'/assets/{h}/schema.json',
                             '/', '/index.html', '/assets/index-abc.js', '/public/x', '/healthz'):
                    in_gateway, classes = bool(gateway.match(path)), bool(tiles.match(path)) + session(path) + api(path)
                    self.assertEqual(classes, 1 if in_gateway else 0, path)

    def test_the_web_app_is_served_from_its_precompressed_copies(self):
        for name, (site, _, _) in self.parsed.items():
            with self.subTest(name):
                web = next(children for head, children in site if head == 'handle')
                served = [children for head, children in web if head == 'file_server']
                self.assertEqual(served, [[('precompressed br gzip', None)]])

    def test_only_content_named_web_files_are_kept_without_asking(self):
        for name, (site, matchers, _) in self.parsed.items():
            with self.subTest(name):
                web = next(children for head, children in site if head == 'handle')
                named = {head: [line for line, _ in children] for head, children in web if head.startswith('@')}
                pattern = re.compile(named['@hashed'][0].split(None, 1)[1])
                for path, kept in (('/assets/index-BqX1_z-9.js', True), ('/assets/Workspace-a1B2c3D4.css', True),
                                   ('/index.html', False), ('/', False), ('/assets/maplibre-gl-worker.mjs', False)):
                    self.assertEqual(bool(pattern.search(path)), kept, path)
                # Without `file`, a missing name would be answered with index.html and kept for a year.
                self.assertEqual([named['@hashed'][1:], named['@worker']],
                                 [['file'], ['path /assets/maplibre-gl-worker.mjs', 'query v=*', 'file']])
                keep = 'Cache-Control "public, max-age=31536000, immutable"'
                self.assertEqual([head for head, _ in next(children for head, children in web if head == 'route')],
                                 ['header Cache-Control no-cache', f'header @hashed {keep}', f'header @worker {keep}'])
                self.assertIn('/.vite/*', matchers['@closed'][0].split())

    def test_each_class_has_its_code_and_bounds_inside_the_validated_range(self):
        for name, (_, _, handle) in self.parsed.items():
            for head, children in handle[0][1][:3]:
                cls = head.split()[2]
                settings = dict(line.split() for line, _ in children)
                with self.subTest(name, cls=cls):
                    self.assertEqual(settings['code'], CODES[cls])
                    self.assertEqual(settings['wait'], '100ms')
                    self.assertGreater(int(settings['active']), 0)
                    self.assertGreaterEqual(int(settings['queued']), 0)

    def bounds(self, cls):
        _, _, handle = self.parsed['Caddyfile.cloudflare']
        head, children = next((h, c) for h, c in handle[0][1] if h.split()[:3][-1] == cls)
        s = dict(line.split() for line, _ in children)
        return int(s['active']), int(s['queued']), int(s['wait'].removesuffix('ms')) / 1000

    def test_bounds_clear_the_measured_1x_peaks_and_bound_the_tile_wait(self):
        found = {}
        for run, (folder, prefix, steps) in RUNS.items():
            if any(folder.glob(f'{prefix}-*-responses.jsonl.gz')):
                found[run] = peaks(folder, prefix, steps)
                print(json.dumps({'run': run, 'peaks_from': 'response rows', 'tiles': found[run][0], 'dynamic': found[run][1]}))
                self.assertEqual(found[run], RECORDED_PEAKS[run], f'{run}: re-derived peaks differ from README.md')
            else:
                found[run] = RECORDED_PEAKS[run]
                print(json.dumps({'run': run, 'peaks_from': 'README.md (rows not present locally)'}))
        tiles, api = self.bounds('tiles'), self.bounds('api')
        self.assertGreaterEqual(tiles[0], MARGIN * max(p[0] for p in found.values()))
        self.assertGreaterEqual(api[0], MARGIN * max(p[1] for p in found.values()))
        self.assertLess((tiles[0] + tiles[1]) / HOLD_TILES_PER_S + tiles[2], WAIT_BOUND_S)

    def test_session_slots_are_the_edges_own_limits(self):
        # The edge resolves a session through at most `inflight` concurrent Identity calls and holds at most `admitted`
        # requests; one more of either is refused there with 429. Both are read from the code, so a change there fails here.
        def slots(path, field):
            found = re.findall(field + r':\s*make\(chan struct\{\}, (\d+)\)', (ROOT/path).read_text())
            self.assertEqual(len(found), 1, field)
            return int(found[0])
        inflight, admitted = slots('internal/identity/java_client.go', 'inflight'), slots('internal/identity/java_relay.go', 'admitted')
        session, api = self.bounds('session'), self.bounds('api')
        self.assertEqual(session[0], inflight, 'session active slots are the edge\'s concurrent Identity calls')
        self.assertEqual(session[0] + api[0], admitted, 'api and session together fill the edge\'s request slots and no more')

    def test_session_slots_clear_the_measured_session_peaks(self):
        found = {}
        for run in ('20261220T134347Z', '20261221T073448Z'):  # committed with their receipts
            start = json.loads((SESSION_RUNS/run/'report.json').read_text())['stages']['stress']['start_epoch']
            found[run] = session_peaks(sorted((SESSION_RUNS/run).glob('stress-*-sessions.jsonl')), start)
        self.assertLessEqual(max(p[0] for p in found.values()), SESSION_PEAK_1X)
        self.assertEqual(max(p[1] for p in found.values()), SESSION_PEAK_OVERLOAD, found)
        active, queued, _ = self.bounds('session')
        self.assertGreaterEqual(active, MARGIN * SESSION_PEAK_1X)
        self.assertGreaterEqual(active, SESSION_PEAK_OVERLOAD, 'no queueing even in the overload steps')
        self.assertGreaterEqual(queued, active, 'one full batch may wait')

    def test_the_proxy_image_accepts_the_rendered_caddyfile(self):
        image = os.environ.get('MAPS_PROXY_IMAGE')
        if not image or not shutil.which('docker'):
            self.skipTest('MAPS_PROXY_IMAGE not set: caddy validate runs in the Phase 1 image only when named')
        with tempfile.TemporaryDirectory() as raw:
            text = (ROOT/'deploy/Caddyfile.production.example').read_text()
            Path(raw, 'Caddyfile').write_text(text)
            done = subprocess.run(['docker', 'run', '--rm', '-e', 'MAPS_PUBLIC_HOST=maps.example.test', '-v', f'{raw}:/cfg:ro',
                                   '--entrypoint', 'caddy', image, 'adapt', '--config', '/cfg/Caddyfile', '--adapter', 'caddyfile'],
                                  capture_output=True, text=True, timeout=120)
            self.assertEqual(done.returncode, 0, done.stderr[-600:])
            config = json.loads(done.stdout)
            handlers = json.dumps(config)
            self.assertEqual(handlers.count('"handler": "maps_admission"'), 3)


if __name__ == '__main__':
    unittest.main()
