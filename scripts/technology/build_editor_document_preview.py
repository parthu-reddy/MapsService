#!/usr/bin/env python3
"""Build the new isolated preview, preserving the historical browser-tested page."""
from pathlib import Path
import datetime,hashlib,json,shutil,subprocess
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 run=ROOT/'evidence/P02/editor-document-builds'/datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 base=ROOT/'experiments/P02';out=ROOT/'.tools/P02/editor-next-preview'
 files=[Path(__file__),base/'package-lock.json',base/'tsconfig.json',base/'ring-composition.ts',base/'editor-style.ts',base/'editor-vertices.ts']+list((base/'editor-next').glob('*'));files=[p for p in files if p.is_file()];inputs={str(p.relative_to(ROOT)):sha(p) for p in files}
 argv=['npm','--prefix',str(base),'exec','--','tsc','-p',str(base/'editor-next/tsconfig.json')]
 p=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=60);(run/'compiler.stdout').write_text(p.stdout);(run/'compiler.stderr').write_text(p.stderr);errors=[]
 if p.returncode:errors.append('TypeScript compilation failed')
 if not errors:
  (out/'vendor').mkdir(parents=True,exist_ok=True)
  for asset in ['maplibre-gl/dist/maplibre-gl.mjs','maplibre-gl/dist/maplibre-gl-shared.mjs','maplibre-gl/dist/maplibre-gl-worker.mjs','maplibre-gl/dist/maplibre-gl.css','terra-draw/dist/terra-draw.umd.js','terra-draw-maplibre-gl-adapter/dist/terra-draw-maplibre-gl-adapter.umd.js']:
   shutil.copyfile(base/'node_modules'/asset,out/'vendor'/Path(asset).name)
  shutil.copyfile(base/'editor-next/index.html',out/'index.html')
 for rel,digest in inputs.items():
  if sha(ROOT/rel)!=digest:errors.append('Input changed during build: '+rel)
 report={'outcome':'failed' if errors else 'built_not_browser_validated','command':argv,'exit_code':p.returncode,'errors':errors,'inputs_sha256':inputs,'assets_sha256':{str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file()},'artifacts_sha256':{p.name:sha(p) for p in run.iterdir()},'serve_command':['python3','-m','http.server','8785','--bind','127.0.0.1','--directory',str(out)],'scope':'Separate local feasibility preview. Old editor preview on 8765 remains unchanged. No current rendered-browser or physical-input acceptance.'}
 (run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'evidence':str(run.relative_to(ROOT)),'outcome':report['outcome'],'errors':errors}));return bool(errors)
if __name__=='__main__':raise SystemExit(main())
