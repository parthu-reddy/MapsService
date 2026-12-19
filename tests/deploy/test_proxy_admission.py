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
HOLD_TILES_PER_S = 256.3
MARGIN, WAIT_BOUND_S = 1.6, 1.0
CODES = {'tiles': 'PROXY_TILE_BUSY', 'api': 'PROXY_API_BUSY'}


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
    matchers = {head.split()[0]: head.split(None, 2)[1:] for head, children in site if head.startswith('@') and children is None}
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


class ProxyAdmission(unittest.TestCase):
    def setUp(self):
        self.parsed = {path.name: admission(path.read_text()) for path in CADDYFILES}

    def test_every_gateway_request_is_in_exactly_one_class_ahead_of_the_gateway(self):
        for name, (site, matchers, handle) in self.parsed.items():
            with self.subTest(name):
                self.assertEqual([head for head, _ in handle], ['route'], 'admission runs inside one route block')
                route = handle[0][1]
                heads = [head.split() for head, _ in route]
                self.assertEqual([h[:3] for h in heads[:2]], [['maps_admission', '@tiles', 'tiles'], ['maps_admission', '@api', 'api']])
                self.assertEqual(heads[2][0], 'reverse_proxy', 'admission comes before reverse_proxy')
                gateway = re.compile(next(children for head, children in site if head == '@gateway')[0][0].split(None, 1)[1])
                tiles = re.compile(matchers['@tiles'][1]) if matchers['@tiles'][0] == 'path_regexp' else None
                self.assertIsNotNone(tiles)
                self.assertEqual(matchers['@api'], ['path', '/api/*'])
                api = lambda p: p.startswith('/api/')
                h = 'a' * 64
                for path in ('/api/v1/areas', '/api/v1/routes/calculate', '/terrain/12/1/2.webp', f'/public/{h}/tiles/1/2/3.mvt',
                             f'/public/{h}/basemap.json', f'/assets/{h}/basemap.pmtiles', f'/assets/{h}/schema.json',
                             '/', '/index.html', '/assets/index-abc.js', '/public/x', '/healthz'):
                    in_gateway, classes = bool(gateway.match(path)), bool(tiles.match(path)) + api(path)
                    self.assertEqual(classes, 1 if in_gateway else 0, path)

    def test_each_class_has_its_code_and_bounds_inside_the_validated_range(self):
        for name, (_, _, handle) in self.parsed.items():
            for head, children in handle[0][1][:2]:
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
            self.assertEqual(handlers.count('"handler": "maps_admission"'), 2)


if __name__ == '__main__':
    unittest.main()
