#!/usr/bin/env python3
"""Report the current gate blockers; do not promote or alter source manifests."""
from pathlib import Path
import datetime,hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[2];run=ROOT/'evidence/P01/candidate-admission-review'/datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
intake=ROOT/'evidence/P01/resource-intake/20261019T085724.151791Z/report.json';manifests=[r['manifest'] for r in json.loads(intake.read_text())['files'] if 'manifest' in r];manifests.append('data/manifests/sources/osm-bengaluru-reference-complete-sample/20261019T085207.794630Z-15b10023.json')
report={'scope':'Current-source independent gate check; expected blocked is retained, not source admission','at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sources':[],'commands':[],'production_admitted':False,'errors':[],'inputs_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),ROOT/'tools/source_intake.py',ROOT/'contracts/schemas/source-manifest.schema.json']}}
for i,mp in enumerate(manifests):
 path=ROOT/mp;manifest=json.loads(path.read_text());argv=['python3','tools/source_intake.py','check',mp];p=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True,timeout=30);(run/f'{i}-check.stdout').write_text(p.stdout);(run/f'{i}-check.stderr').write_text(p.stderr)
 report['commands'].append({'argv':argv,'exit_code':p.returncode,'expected':'nonzero while actual-source gates pending'})
 if p.returncode==0 or manifest['production_admitted']:report['errors'].append('Unexpected production eligibility: '+mp)
 report['sources'].append({'manifest':mp,'manifest_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'source_sha256':manifest['sha256'],'gates':{k:manifest[k] for k in ['availability_gate','authority_gate','permission_gate','technical_quality_gate']},'observed':json.loads(p.stdout) if p.stdout.strip().startswith('{') else p.stdout})
report['outcome']='expected_gate_blockers_verified' if not report['errors'] else 'failed';report['artifacts_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in run.iterdir() if p.is_file()};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'evidence':str(run.relative_to(ROOT)),'outcome':report['outcome'],'sources':len(report['sources']),'errors':report['errors']},indent=2));raise SystemExit(bool(report['errors']))
