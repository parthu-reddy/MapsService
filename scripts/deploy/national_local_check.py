#!/usr/bin/env python3
"""Serve the prepared national basemap locally through the same chain the VM runs, for a browser check before cutover:
Martin (pinned image, the archive mounted read-only) -> maps-public (verifies the manifest's sampled tiles) and maps-assets
(the OSM display bundle) behind one origin, plus a small MapLibre page that loads the bundle's own style over India.

    python3 scripts/deploy/national_basemap.py prepare --build <build dir>
    python3 scripts/deploy/national_local_check.py [--port 38310]       # prints the URL; Ctrl-C stops everything it started

The page is a check of tiles, style and attribution, not of apps/web.
"""
import argparse
import http.client
import json
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import stack_build  # noqa: E402

GO = ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go'
OUT = ROOT/'.tools/deploy/oracle-staging/national'
MAPLIBRE = ROOT/'apps/web/node_modules/maplibre-gl/dist'
PAGE = """<!doctype html><meta charset=utf-8><title>India basemap check</title>
<link rel=stylesheet href=/vendor/maplibre-gl.css><style>html,body,#map{margin:0;height:100%%}</style><div id=map></div>
<script type=module>
import {Map as M,AttributionControl,NavigationControl} from '/vendor/maplibre-gl.mjs';
const sites={india:[[80,23],4],bengaluru:[[77.5946,12.9716],13],delhi:[[77.209,28.6139],12],mumbai:[[72.8777,19.076],12],kolkata:[[88.3639,22.5726],12],guwahati:[[91.7362,26.1445],11]};
const q=new URLSearchParams(location.search),s=sites[q.get('at')||'india'];
const map=window.map=new M({container:'map',style:'%(style)s',center:s[0],zoom:s[1],attributionControl:false,localIdeographFontFamily:false});
map.addControl(new NavigationControl());map.addControl(new AttributionControl({compact:false}));
window.errors=[];map.on('error',e=>window.errors.push(String(e.error&&e.error.message||e)));
map.on('idle',()=>{document.title='idle';window.idle=true});
</script>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--port', type=int, default=38310)
    args = parser.parse_args()
    info = json.loads((OUT/'national.json').read_text())
    snapshot, bundle = OUT/'public-maps/snapshot', OUT/'map-assets/bundle'
    snapshot_raw, bundle_raw = (snapshot/'manifest.json').read_bytes(), (bundle/'manifest.json').read_bytes()
    stack_build.admit(snapshot_raw, 'snapshot'); stack_build.admit(bundle_raw, 'bundle')
    origin = f'http://127.0.0.1:{args.port}'
    revision, release_url = stack_build.release(origin, snapshot_raw, bundle_raw)
    work = Path(tempfile.mkdtemp(prefix='national-check-'))
    martin_name = f'national-check-martin-{args.port}'
    (work/'martin.yaml').write_text("listen_addresses: '0.0.0.0:3000'\nworker_processes: 2\ncache:\n  size_mb: 0\nweb_ui: disable\nmbtiles:\n  sources:\n    basemap: /basemap/basemap.mbtiles\n")
    (work/'public.json').write_text(json.dumps(dict(directory=str(snapshot), public_url=origin + '/', martin_url=f'http://127.0.0.1:{args.port + 1}')))
    (work/'assets.json').write_text(json.dumps(dict(directory=str(bundle), public_url=origin + '/', tilejson=stack_build.tile_url(origin, snapshot_raw))))
    started = []
    try:
        pin = [line.split('=', 1)[1] for line in (ROOT/'deploy/pins/martin.env').read_text().splitlines() if line.startswith('MARTIN_SOURCE=')][0]
        subprocess.run(['docker', 'run', '-d', '--rm', '--name', martin_name, '-p', f'127.0.0.1:{args.port + 1}:3000', '-v', f'{work}/martin.yaml:/martin.yaml:ro',
                        '-v', f'{Path(info["archive_path"]).parent}:/basemap:ro', pin, '--config', '/martin.yaml'], check=True, capture_output=True)
        time.sleep(4)
        for name, cmd, config, env, port in (('public', 'maps-public', 'public.json', 'MAPS_PUBLIC_CONFIG', args.port + 2), ('assets', 'maps-assets', 'assets.json', 'MAPS_ASSETS_CONFIG', args.port + 3)):
            subprocess.run([str(GO), 'build', '-o', str(work/cmd), f'./cmd/{cmd}'], cwd=ROOT, check=True)
            started.append(subprocess.Popen([str(work/cmd)], env={'PATH': '/usr/bin:/bin', env: str(work/config), 'MAPS_LISTEN_ADDR': f'127.0.0.1:{port}'},
                                            stdout=open(work/f'{name}.log', 'w'), stderr=subprocess.STDOUT))
        time.sleep(3)
        for process, name in zip(started, ('public', 'assets')):
            if process.poll() is not None:
                raise SystemExit(f'{name} exited: {(work/f"{name}.log").read_text()}')
        routes = {'/public/': args.port + 2, '/assets/': args.port + 3}
        style = f'{origin}/assets/{revision}/styles/streets.json'

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                for prefix, port in routes.items():
                    if self.path.startswith(prefix):
                        connection = http.client.HTTPConnection('127.0.0.1', port, timeout=20)
                        connection.request('GET', self.path, headers={k: v for k, v in self.headers.items() if k.lower() in ('accept-encoding', 'range', 'if-none-match')})
                        response = connection.getresponse()
                        body = response.read()
                        self.send_response(response.status)
                        for k, v in response.getheaders():
                            if k.lower() in ('content-type', 'content-encoding', 'etag', 'cache-control', 'vary'):
                                self.send_header(k, v)
                        self.send_header('Content-Length', str(len(body)))
                        self.end_headers(); self.wfile.write(body)
                        return
                name = self.path.split('?')[0]
                if name.startswith('/vendor/') and (MAPLIBRE/name[8:]).is_file():
                    data = (MAPLIBRE/name[8:]).read_bytes()
                    self.send_response(200); self.send_header('Content-Type', 'text/css' if name.endswith('.css') else 'text/javascript')
                    self.send_header('Content-Length', str(len(data))); self.end_headers(); self.wfile.write(data); return
                data = (PAGE % dict(style=style)).encode()
                self.send_response(200); self.send_header('Content-Type', 'text/html'); self.send_header('Content-Length', str(len(data))); self.end_headers(); self.wfile.write(data)

            def log_message(self, *a):
                pass
        server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
        print(json.dumps(dict(url=origin + '/', release_url=release_url, style=style, snapshot_revision=stack_build.sha256(snapshot_raw))), flush=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        pass
    finally:
        for process in started:
            process.terminate()
        subprocess.run(['docker', 'stop', martin_name], capture_output=True)


if __name__ == '__main__':
    main()
