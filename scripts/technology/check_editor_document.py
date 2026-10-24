#!/usr/bin/env python3
"""Record isolated editor document/vendor tests; this cannot accept browser input."""
from pathlib import Path
import datetime,hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 run=ROOT/'evidence/P02/editor-document'/datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 base=ROOT/'experiments/P02';files=[Path(__file__),base/'package-lock.json',base/'ring-composition.ts',base/'editor-style.ts',base/'editor-vertices.ts']+list((base/'editor-next').glob('*'));files=[p for p in files if p.is_file()];inputs={str(p.relative_to(ROOT)):sha(p) for p in files};commands=[];errors=[]
 for name,argv in [('document-tests',['node','--test','--test-reporter=tap',str(base/'editor-next/area-document.test.mjs')]),('existing-editor-tests',['node','--test',str(base/'ring-composition.test.mjs'),str(base/'editor-style.test.mjs'),str(base/'editor-vertices.test.mjs')]),('types',['npm','--prefix',str(base),'exec','--','tsc','--noEmit','-p',str(base/'editor-next/tsconfig.json')])]:
  try:
   p=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=60);(run/(name+'.stdout')).write_text(p.stdout);(run/(name+'.stderr')).write_text(p.stderr);commands.append({'name':name,'command':argv,'exit_code':p.returncode})
   if p.returncode:errors.append(name+' failed')
  except subprocess.TimeoutExpired as e:
   (run/(name+'.timeout.stdout')).write_bytes(e.stdout or b'');(run/(name+'.timeout.stderr')).write_bytes(e.stderr or b'');errors.append(name+' timed out');commands.append({'name':name,'command':argv,'exit_code':None})
 for rel,digest in inputs.items():
  if sha(ROOT/rel)!=digest:errors.append('Input changed during run: '+rel)
 report={'outcome':'failed' if errors else 'passed_document_and_vendor_unit_checks','errors':errors,'commands':commands,'inputs_sha256':inputs,'artifacts_sha256':{p.name:sha(p) for p in run.iterdir()},'scope':'Isolated TypeScript document/history/topology guards and actual Terra Draw validator/store tests. No rendered interaction, actual touch or server acceptance.','browser_acceptance':False,'production_ready':False}
 (run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'evidence':str(run.relative_to(ROOT)),'outcome':report['outcome'],'errors':errors}));return bool(errors)
if __name__=='__main__':raise SystemExit(main())
