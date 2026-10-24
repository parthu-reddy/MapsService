#!/usr/bin/env python3
"""Exercise real CI gate commands with temporary adverse fixtures, retaining failures."""
from pathlib import Path
import argparse,datetime,hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--observations',type=Path,required=True);args=ap.parse_args();observations=args.observations.resolve();observations.relative_to(ROOT/'evidence')
 rid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P03/ci-adverse-controls'/rid;run.mkdir(parents=True);temp=ROOT/'.tools/P03'/rid;temp.mkdir(parents=True);canary=ROOT/'tests/foundation'/('.canary-'+rid);rows=[];created=False
 def capture(name,argv):
  p=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True,timeout=30);(run/(name+'.stdout')).write_text(p.stdout);(run/(name+'.stderr')).write_text(p.stderr);rows.append({'name':name,'argv':argv,'exit_code':p.returncode,'expected_nonzero':True});return p
 try:
  with canary.open('x') as f:f.write('gh'+'p_'+'a'*36+'\n')
  created=True;p=capture('secret-canary',['python3','scripts/dev/repository_guard.py']);value=json.loads(p.stdout)
  if not p.returncode or not any(x['path']==str(canary.relative_to(ROOT)) for x in value['findings']):raise ValueError('Actual CI secret gate did not reject canary')
  spec=json.loads((ROOT/'contracts/openapi/maps-v1.json').read_text());spec['components']['schemas']['Capabilities']['properties']['country_iso']['const']='INVALID_TEST_COUNTRY';bad=temp/'broken-openapi.json';bad.write_text(json.dumps(spec)+'\n');p=capture('broken-contract',['node','scripts/dev/check_http_contract.mjs',str(observations),str(bad)])
  if not p.returncode:raise ValueError('Actual CI contract gate accepted mismatched schema')
  report={'passed':True,'commands':rows,'scope':'Two actual CI gate commands reject deliberate synthetic fixtures. This is not a hosted CI dispatch, credential audit or a product/domain acceptance.','canary_content_not_recorded':True,'broken_fixture_sha256':sha(bad),'original_contract_unchanged_sha256':sha(ROOT/'contracts/openapi/maps-v1.json'),'inputs_sha256':{str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),observations,ROOT/'scripts/dev/repository_guard.py',ROOT/'scripts/dev/check_http_contract.mjs',ROOT/'contracts/openapi/maps-v1.json']}}
 finally:
  if created:canary.unlink()
 report['canary_removed']=not canary.exists();report['artifacts_sha256']={p.name:sha(p) for p in run.iterdir() if p.is_file()};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'evidence':str(run.relative_to(ROOT)),'passed':report['passed'],'exit_codes':[x['exit_code'] for x in rows],'canary_removed':report['canary_removed']},indent=2))
if __name__=='__main__':main()
