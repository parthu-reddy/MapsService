#!/usr/bin/env python3
"""Validate the one assembled regional boundary in pinned PostGIS."""
from pathlib import Path
import argparse,base64,datetime,hashlib,json,secrets,subprocess,time
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--sample-dir',default='evidence/P01/regional-boundary-assembly/20261019T103320.207102Z');args=ap.parse_args()
 rid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P01/regional-boundary-postgis'/rid;run.mkdir(parents=True)
 runtime=ROOT/'.tools/P01'/rid;runtime.mkdir(parents=True,mode=0o700);name='maps-p01-postal-'+secrets.token_hex(5);label='mapsservice.p01.run='+rid
 config=ROOT/'config/technology/P02-candidates.json';samples=[ROOT/args.sample_dir/'assembled-boundary.geojson']
 for sample in samples:sample.resolve().relative_to(ROOT/'evidence/P01/regional-boundary-assembly')
 expected=sum(len(json.loads(p.read_text())['features']) for p in samples)
 if not 0<expected<=32:raise ValueError('Tiny feature cap exceeded')
 report={'run_id':rid,'scope':'One assembled boundary from a regional OSM candidate; no national import, political conformance or source admission; PostGIS amd64 emulated locally','commands':[],'errors':[],'production_admitted':False,'inputs_sha256':{str(p.relative_to(ROOT)):sha(p) for p in [config,Path(__file__),*samples]}}
 env=runtime/'database.env';created=False
 def call(key,argv,data=None,required=True,timeout=60):
  try:
   r=subprocess.run(argv,input=data,text=True,capture_output=True,timeout=timeout);out,err,code=r.stdout,r.stderr,r.returncode
  except subprocess.TimeoutExpired:out,err,code='','Timed out',124
  (run/(key+'.stdout')).write_text(out);(run/(key+'.stderr')).write_text(err)
  report['commands'].append({'name':key,'argv':argv,'exit_code':code,'stdin_sha256':hashlib.sha256(data.encode()).hexdigest() if data else None})
  if code and required:raise RuntimeError(key+' failed; retained logs')
  return out,code
 try:
  endpoint,_=call('endpoint',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
  if not endpoint.strip().startswith('unix://'):raise RuntimeError('Local Docker socket required')
  env.write_text('POSTGRES_PASSWORD='+secrets.token_urlsafe(30)+'\nPOSTGRES_DB=probe\n');env.chmod(0o600)
  image=json.loads(config.read_text())['images']['postgis']['platforms']['linux/amd64']
  call('start',['docker','run','--detach','--name',name,'--label',label,'--network','none','--platform','linux/amd64','--memory','768m','--cpus','1','--pids-limit','256','--tmpfs','/var/lib/postgresql:rw,size=536870912','--env-file',str(env),image],timeout=120);created=True
  for n in range(60):
   _,code=call('ready-'+str(n),['docker','exec',name,'pg_isready','-h','127.0.0.1','-U','postgres','-d','probe'],required=False)
   if not code:break
   time.sleep(1)
  else:raise RuntimeError('Database readiness failed')
  rows=[]
  for i,p in enumerate(samples):
   if p.stat().st_size>2_000_000:raise ValueError('Sample exceeds inspection budget')
   rows.append("(%s,convert_from(decode('%s','base64'),'UTF8')::jsonb)"%(i,base64.b64encode(p.read_bytes()).decode()))
  sql="""CREATE EXTENSION IF NOT EXISTS postgis;
CREATE TEMP TABLE candidates AS SELECT id, f->'properties' properties, ST_GeomFromGeoJSON(f->'geometry') g FROM (VALUES %s) v(id,doc) CROSS JOIN LATERAL jsonb_array_elements(doc->'features') f;
DO $$ BEGIN IF ST_IsValid(ST_GeomFromText('POLYGON((0 0,2 2,0 2,2 0,0 0))')) THEN RAISE EXCEPTION 'Independent invalidity control failed'; END IF; END $$;
SELECT 'P01_RESULT:'||jsonb_build_object('postgis_version',postgis_full_version(),'features',count(*),'sample_sources',count(DISTINCT id),'total_parts',sum(ST_NumGeometries(g)),'total_holes',sum((SELECT sum(ST_NumInteriorRings(d.geom)) FROM ST_Dump(g) d)),'total_positions',sum(ST_NPoints(g)),'area_m2',sum(ST_Area(g::geography)),'invalid_count',count(*) FILTER(WHERE NOT ST_IsValid(g)), 'empty_count',count(*) FILTER(WHERE ST_IsEmpty(g)), 'validity_findings',(SELECT coalesce(jsonb_agg(jsonb_build_object('candidate',id,'pin',properties->>'Pincode','reason',ST_IsValidReason(g))),'[]'::jsonb) FROM candidates WHERE NOT ST_IsValid(g)), 'comparisons',(SELECT jsonb_agg(jsonb_build_object('pin',a.properties->>'Pincode','same_properties',a.properties=b.properties,'same_geometry_bytes',ST_AsEWKB(a.g)=ST_AsEWKB(b.g),'topologically_equal',CASE WHEN ST_IsValid(a.g) AND ST_IsValid(b.g) THEN ST_Equals(a.g,b.g) ELSE NULL END)) FROM candidates a JOIN candidates b ON a.properties->>'Pincode'=b.properties->>'Pincode' AND a.id=0 AND b.id=1))::text FROM candidates;
"""%(','.join(rows))
  (run/'probe.sql').write_text(sql)
  out,_=call('inspect',['docker','exec','-i',name,'psql','-X','-At','-v','ON_ERROR_STOP=1','-U','postgres','-d','probe'],data=sql)
  results=[json.loads(line[len('P01_RESULT:'):]) for line in out.splitlines() if line.startswith('P01_RESULT:')]
  if len(results)!=1 or results[0]['features']!=expected or results[0]['sample_sources']!=1:raise ValueError('Unexpected source sample result')
  report['actual']=results[0]
  if results[0]['invalid_count'] or results[0]['empty_count'] or results[0]['total_parts']!=1 or results[0]['total_holes']!=0 or results[0]['total_positions']!=270 or results[0]['area_m2']<=0:raise ValueError('Independent assembly/quality oracle differs')
  report['outcome']='passed_selected_boundary_geometry_not_admitted'
 except Exception as exc:report['errors'].append(type(exc).__name__+': '+str(exc));report['outcome']='failed'
 finally:
  if created:
   call('logs',['docker','logs',name],required=False)
   actual,_=call('label',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p01.run"}}',name],required=False)
   if actual.strip()==rid:call('remove',['docker','rm','--force','--volumes',name],required=False)
   else:report['errors'].append('Cleanup label mismatch')
  env.unlink(missing_ok=True);report['artifacts_sha256']={p.name:sha(p) for p in run.iterdir() if p.is_file()};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({'evidence':str(run.relative_to(ROOT)),'outcome':report['outcome'],'errors':report['errors']},indent=2));return bool(report['errors'])
if __name__=='__main__':raise SystemExit(main())
