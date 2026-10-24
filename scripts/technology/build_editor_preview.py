#!/usr/bin/env python3
"""Build a local-only editor proof page using the actual locked vendor bundles."""
from pathlib import Path
import datetime
import hashlib
import json
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[2]
rid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
run=ROOT/'evidence/P02/editor-preview-builds'/rid;run.mkdir(parents=True)
out=ROOT/'.tools/P02/editor-preview';(out/'vendor').mkdir(parents=True,exist_ok=True)
base=ROOT/'experiments/P02'
argv=['npm','--prefix',str(base),'exec','--','tsc','-p',str(base/'tsconfig.preview.json')]
p=subprocess.run(argv,cwd=base,capture_output=True,text=True,timeout=60)
(run/'compiler.log').write_text(p.stdout+p.stderr)
if p.returncode:
    print(json.dumps({'outcome':'failed','command':argv,'exit_code':p.returncode,'evidence':str(run.relative_to(ROOT))}));raise SystemExit(p.returncode)
assets=['maplibre-gl/dist/maplibre-gl.mjs','maplibre-gl/dist/maplibre-gl-shared.mjs','maplibre-gl/dist/maplibre-gl-worker.mjs',
        'maplibre-gl/dist/maplibre-gl.css','terra-draw/dist/terra-draw.umd.js',
        'terra-draw-maplibre-gl-adapter/dist/terra-draw-maplibre-gl-adapter.umd.js']
for asset in assets:shutil.copyfile(base/'node_modules'/asset,out/'vendor'/Path(asset).name)
shutil.copyfile(base/'editor-proof.html',out/'index.html')
inputs=[Path(__file__),base/'package-lock.json',base/'tsconfig.json',base/'tsconfig.preview.json',base/'browser-proof.ts',base/'ring-composition.ts',base/'editor-style.ts',base/'editor-vertices.ts',base/'editor-proof.html']
report={'outcome':'built_not_browser_validated','command':argv,'exit_code':p.returncode,
        'inputs_sha256':{str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in inputs},
        'assets_sha256':{str(f.relative_to(out)):hashlib.sha256(f.read_bytes()).hexdigest() for f in out.rglob('*') if f.is_file()},
        'serve_command':['python3','-m','http.server','8765','--bind','127.0.0.1','--directory',str(out)],
        'scope':'Local engineering proof page; no deployed application or third-party runtime assets'}
(run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'outcome':report['outcome'],'evidence':str(run.relative_to(ROOT))}))
