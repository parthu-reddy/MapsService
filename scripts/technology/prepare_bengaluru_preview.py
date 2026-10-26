#!/usr/bin/env python3
"""Prepare the isolated local city viewer from a verified measured archive."""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import shutil
import socket
import subprocess
import time
import urllib.request
from bengaluru_city_style import style

ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run', type=Path, required=True)
    ap.add_argument('--reuse-native-report', type=Path)
    ap.add_argument('--tile-port', type=int, default=8801)
    ap.add_argument('--viewer-port', type=int, default=8800)
    ap.add_argument('--existing-static', action='store_true', help='Prepare a new directory while the previous static server is retained')
    a = ap.parse_args()
    parent = a.run.resolve()
    context = json.loads((parent/'report.json').read_text())
    rid = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = parent/'viewer-preparation'/rid
    out.mkdir(parents=True)
    started = time.monotonic()
    commands, errors, owned = [], [], {}
    report = dict(status='running', run_id=rid, commands=commands, errors=errors,
                  production_ready=False, active_resources=owned)

    def call(stage, argv, timeout=60):
        before = time.monotonic()
        p = subprocess.run(argv, cwd=ROOT, capture_output=True, timeout=timeout)
        (out/(stage+'.stdout')).write_bytes(p.stdout)
        (out/(stage+'.stderr')).write_bytes(p.stderr)
        commands.append(dict(operation='bengaluru_preview', stage=stage, run_id=rid, argv=argv,
                             elapsed_seconds=time.monotonic()-before, exit_code=p.returncode,
                             error_kind='none' if p.returncode == 0 else 'command_failed'))
        if p.returncode:
            raise RuntimeError('command_failed')
        return p.stdout

    try:
        if not (1024 <= a.tile_port <= 65535 and 1024 <= a.viewer_port <= 65535) or a.tile_port == a.viewer_port:
            raise ValueError('invalid_loopback_ports')
        tile_origin='http://127.0.0.1:'+str(a.tile_port)
        viewer_origin='http://127.0.0.1:'+str(a.viewer_port)
        runtime = ROOT/context['runtime']
        viewer = runtime/'viewer'
        viewer.mkdir(exist_ok=True)
        verified = json.loads((parent/'city-artifact-verification.json').read_text())
        if verified['status'] != 'passed':
            raise ValueError('archive_verification_required')
        archive = ROOT/verified['archive']
        if sha(archive) != verified['archive_sha256']:
            raise ValueError('archive_drift')
        retained = None
        if a.reuse_native_report:
            prior = json.loads(a.reuse_native_report.read_text())
            if prior['status'] != 'prepared_pending_browser' or prior['archive_sha256'] != sha(archive):
                raise ValueError('retained_native_identity_mismatch')
            retained = prior['active_resources']
            if retained['loopback_tile_port'] != a.tile_port:
                raise ValueError('retained_native_port_mismatch')
            observed = call('native-owner', ['docker', 'inspect', '--format',
                            '{{index .Config.Labels "mapsservice.bengaluru.preview"}}', retained['container']]).decode().strip()
            if retained['label'] != 'mapsservice.bengaluru.preview='+observed:
                raise ValueError('retained_native_owner_mismatch')
        else:
            for port in ([a.tile_port] if a.existing_static else [a.viewer_port,a.tile_port]):
                with socket.socket() as s:
                    s.bind(('127.0.0.1', port))
        base = ROOT/'experiments/P02'
        source = base/'bengaluru-city'
        fonts = base/'cartographic/fonts'
        for row in json.loads((fonts/'font-lock.json').read_text())['files']:
            if sha(fonts/row['file']) != row['sha256']:
                raise ValueError('font_drift')
        inputs = [Path(__file__), ROOT/'scripts/technology/bengaluru_city_style.py',
                  ROOT/'scripts/sources/bengaluru_preview_places.py',
                  parent/'city-artifact-verification.json', base/'package-lock.json',
                  base/'tsconfig.json', ROOT/'config/technology/P02-candidates.json',
                  *[p for p in source.iterdir() if p.is_file()], *[p for p in fonts.iterdir() if p.is_file()]]
        report['inputs_sha256'] = {str(p.relative_to(ROOT)): sha(p) for p in inputs}
        for folder in ['vendor', 'fonts']:
            (viewer/folder).mkdir(exist_ok=True)
        for p in fonts.iterdir():
            if p.is_file():
                shutil.copyfile(p, viewer/'fonts'/p.name)
        for filename in ['maplibre-gl.mjs', 'maplibre-gl.css', 'maplibre-gl-worker.mjs', 'maplibre-gl-shared.mjs']:
            shutil.copyfile(base/'node_modules/maplibre-gl/dist'/filename, viewer/'vendor'/filename)
        html=(source/'index.html').read_text().replace('http://127.0.0.1:8801',tile_origin)
        (viewer/'index.html').write_text(html)
        call('typecheck', ['node', str(base/'node_modules/typescript/bin/tsc'), '-p', str(source/'tsconfig.json')])
        call('compile', ['node', str(base/'node_modules/typescript/bin/tsc'), '-p', str(source/'tsconfig.json'),
                         '--noEmit', 'false', '--outDir', str(viewer)])
        (viewer/'style.json').write_text(json.dumps(style(tile_origin,viewer_origin), indent=2)+'\n')
        call('validate-style', ['node', str(base/'node_modules/@maplibre/maplibre-gl-style-spec/dist/gl-style-validate.cjs'),
                                str(viewer/'style.json')])
        # Preserve the earlier one-off gazetteer, then regenerate reproducibly.
        if (viewer/'places.json').exists():
            shutil.copyfile(viewer/'places.json', out/'prior-places.json.snapshot')
            (viewer/'places.json').unlink()
        call('places', [str(ROOT/'.tools/pyosmium/bin/python'), 'scripts/sources/bengaluru_preview_places.py',
                        '--source', str(runtime/'city.osm.pbf'), '--sha256', context['extraction']['output_sha256'],
                        '--output', str(viewer/'places.json'), '--report', str(out/'places.json')])
        pins = json.loads((ROOT/'config/technology/P02-candidates.json').read_text())
        image = pins['images']['martin']['platforms']['linux/arm64']
        name = 'maps-bengaluru-city-'+rid.lower().replace('.', '-')
        network = name+'-ingress'
        label = 'mapsservice.bengaluru.preview='+rid
        if retained:
            owned.update(retained)
        else:
            call('network', ['docker', 'network', 'create', '--label', label, network])
            owned.update(network=network, label=label)
            call('native', ['docker', 'run', '--detach', '--name', name, '--label', label, '--pull', 'never',
                       '--platform', 'linux/arm64', '--network', network, '--publish', '127.0.0.1:'+str(a.tile_port)+':3000',
                       '--memory', '512m', '--memory-swap', '512m', '--cpus', '1', '--pids-limit', '128',
                       '--read-only', '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges:true',
                       '--tmpfs', '/tmp:rw,size=16777216',
                       '--mount', 'type=bind,src='+str(archive)+',dst=/data/bengaluru.mbtiles,readonly',
                       '--mount', 'type=bind,src='+str(fonts)+',dst=/fonts,readonly',
                       image, '--workers', '2', '--cache-size', '32', '--font', '/fonts', '/data/bengaluru.mbtiles'])
            owned.update(container=name, loopback_tile_port=a.tile_port, loopback_viewer_port=a.viewer_port)
        for _ in range(30):
            try:
                with urllib.request.urlopen(tile_origin+'/bengaluru', timeout=1) as response:
                    tilejson = json.load(response)
                break
            except OSError:
                time.sleep(.25)
        else:
            raise RuntimeError('tile_readiness_deadline')
        report.update(status='prepared_pending_browser', archive_sha256=sha(archive), image_pin=image,
                      tilejson=tilejson, viewer=str(viewer.relative_to(ROOT)),
                      preview_assets_sha256={str(p.relative_to(viewer)): sha(p) for p in viewer.rglob('*') if p.is_file()},
                      tile_origin=tile_origin, viewer_origin=viewer_origin,
                      serve_command=['python3', '-m', 'http.server', str(a.viewer_port), '--bind', '127.0.0.1', '--directory', str(viewer)])
    except Exception as error:
        errors.append(dict(operation='bengaluru_preview', stage='prepare', run_id=rid,
                           elapsed_seconds=time.monotonic()-started, error_kind=type(error).__name__,
                           cause='retained_native_port_mismatch' if isinstance(error,ValueError) and error.args==('retained_native_port_mismatch',) else 'preparation_failed'))
        report['status'] = 'failed'
    finally:
        report['elapsed_seconds'] = time.monotonic()-started
        report['scope'] = 'Local city browsing preview. Main application/plan and previous sample retained; no source/production admission.'
        (out/'report.json').write_text(json.dumps(report, indent=2)+'\n')
        print(json.dumps(dict(status=report['status'], report=str((out/'report.json').relative_to(ROOT)), errors=errors)))
    return 1 if errors else 0


if __name__ == '__main__':
    raise SystemExit(main())
