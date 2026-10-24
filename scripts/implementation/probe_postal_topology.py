#!/usr/bin/env python3
"""Measure tiny exact topology/geodesy candidates with frozen independent answers."""
from pathlib import Path
import datetime,hashlib,json,os,secrets,statistics,subprocess,time
from geographiclib.geodesic import Geodesic
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def lit(s):return "'"+s.replace("'","''")+"'"
def main():
 rid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P02/postal-topology'/rid;run.mkdir(parents=True);runtime=ROOT/'.tools/P02'/rid;runtime.mkdir(parents=True,mode=0o700);name='maps-p02-topology-'+secrets.token_hex(5);volume=name+'-data';label='mapsservice.p02.run='+rid;cmds=[];errors=[];created=False;volume_created=False
 report={'run_id':rid,'started_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'commands':cmds,'errors':errors,'scope':'Tiny self-authored topology and WGS84 metric candidate experiments. No postal application, source admission, complete P02 or national capacity acceptance.','production_ready':False}
 def call(label,argv,data=None,required=True):
  p=subprocess.run(argv,cwd=ROOT,text=True,input=data,capture_output=True,timeout=90);(run/(label+'.stdout')).write_text(p.stdout);(run/(label+'.stderr')).write_text(p.stderr);cmds.append({'name':label,'argv':argv,'exit_code':p.returncode,'stdin_sha256':hashlib.sha256(data.encode()).hexdigest() if data else None})
  if required and p.returncode:raise RuntimeError(label+' failed; retained logs')
  return p.stdout,p.returncode
 def sql(label,query):return call(label,['docker','exec','-i',name,'psql','-X','-At','-v','ON_ERROR_STOP=1','-U','postgres','-d','probe'],query)[0]
 def scalar(label,query):return json.loads(sql(label,query).strip())
 def wait(label):
  for i in range(60):
   _,code=call(label+str(i),['docker','exec',name,'pg_isready','-h','127.0.0.1','-U','postgres','-d','probe'],required=False)
   if not code:return
   time.sleep(.5)
  raise RuntimeError('DB did not become ready')
 try:
  endpoint,_=call('endpoint',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
  if not endpoint.strip().startswith('unix://'):raise ValueError('Local Docker required')
  engine,_=call('engine',['docker','version','--format','{{json .Server}}']);report['engine']=json.loads(engine)
  pins=json.loads((ROOT/'config/technology/P02-candidates.json').read_text());image=pins['images']['postgis']['platforms']['linux/amd64'];report['image']=image;report['platform']='linux/amd64 emulated on local arm64';report['resource_caps']={'memory_bytes':805306368,'cpus':1,'fixture_rows_maximum':902,'storage':'Uniquely owned disposable volume; actual size recorded'}
  envfile=runtime/'db.env';envfile.write_text('POSTGRES_PASSWORD='+secrets.token_hex(32)+'\nPOSTGRES_DB=probe\n');envfile.chmod(0o600)
  call('create-own-volume',['docker','volume','create','--label',label,volume]);volume_created=True
  call('start-db',['docker','run','--detach','--name',name,'--label',label,'--network','none','--platform','linux/amd64','--memory','768m','--cpus','1','--pids-limit','256','--mount','type=volume,src='+volume+',dst=/var/lib/postgresql','--env-file',str(envfile),image]);created=True;wait('ready-')
  sql('create-candidate',(ROOT/'experiments/P02/topology/relation.sql').read_text())
  fixture=json.loads((ROOT/'experiments/P02/topology/fixtures.json').read_text());rows=[]
  for case in fixture['cases']:
   a,b=case.get('a',fixture['base']),case['b'];rows.append('('+','.join([lit(case['id']),"ST_GeomFromText("+lit(a)+",4326)","ST_GeomFromText("+lit(b)+",4326)",lit(case['expected'])])+')')
  sql('load-fixtures','CREATE TABLE topology_probe.cases(id text PRIMARY KEY,a geometry,b geometry,expected text);INSERT INTO topology_probe.cases VALUES '+','.join(rows)+';')
  actual=scalar('topology',"SELECT jsonb_agg(jsonb_build_object('id',id,'expected',expected,'actual',topology_probe.relation(a,b),'reverse',topology_probe.relation(b,a),'unchanged',ST_AsEWKB(a)=ST_AsEWKB(ST_GeomFromEWKB(ST_AsEWKB(a))),'a_hash',md5(ST_AsEWKB(a)),'b_hash',md5(ST_AsEWKB(b)))) FROM topology_probe.cases;")
  reverse={'CONTAINS':'WITHIN','WITHIN':'CONTAINS'}
  for row in actual:
   if row['actual']['relation']!=row['expected'] or row['reverse']['relation']!=reverse.get(row['expected'],row['expected']):raise ValueError('Frozen topology mismatch '+row['id'])
   if row['actual']['default_neighbour']!=(row['expected']=='EDGE_NEIGHBOUR'):raise ValueError('Non-edge became adjacency '+row['id'])
   if row['expected']=='EDGE_NEIGHBOUR' and row['actual']['common_line_m']<=0:raise ValueError('Positive shared line lost')
  (run/'topology-results.json').write_text(json.dumps(actual,indent=2)+'\n');report['topology_cases']=len(actual);report['directed_classifications']=len(actual)*2
  # Before/after hashes of stored EWKB prove no SQL candidate mutated canonical input.
  before=scalar('before-hashes',"SELECT jsonb_object_agg(id,md5(ST_AsEWKB(a))||md5(ST_AsEWKB(b))) FROM topology_probe.cases")
  sql('repeat-relations','SELECT topology_probe.relation(a,b) FROM topology_probe.cases')
  after=scalar('after-hashes',"SELECT jsonb_object_agg(id,md5(ST_AsEWKB(a))||md5(ST_AsEWKB(b))) FROM topology_probe.cases")
  if before!=after:raise ValueError('Candidate modified stored canonical geometry')
  report['canonical_ewkb_unchanged']=True
  metric=[]
  for lat in [10,30]:
   for metres in [2.999,3.001,1000]:
    point=Geodesic.WGS84.Direct(lat,77,90,metres);inverse=Geodesic.WGS84.Inverse(lat,77,point['lat2'],point['lon2'])['s12'];a=f'ST_SetSRID(ST_Point(77,{lat}),4326)';b=f"ST_SetSRID(ST_Point({point['lon2']:.17g},{point['lat2']:.17g}),4326)"
    observation=scalar(f'metric-{lat}-{metres}',f"SELECT jsonb_build_object('distance_m',ST_Distance({a}::geography,{b}::geography),'length_m',ST_Length(ST_MakeLine({a},{b})::geography),'within_3m',ST_DWithin({a}::geography,{b}::geography,3),'degree_distance',ST_Distance({a},{b}))")
    if abs(observation['distance_m']-inverse)>.000002 or abs(observation['length_m']-inverse)>.000002 or observation['within_3m']!=(metres<3):raise ValueError('Metric oracle mismatch')
    metric.append({'latitude':lat,'nominal_distance_m':metres,'independent_geographiclib_inverse_m':inverse,'endpoint':[point['lon2'],point['lat2']],'postgis':observation})
  report['metric_oracle']='GeographicLib '+__import__('geographiclib').__version__+' WGS84 Direct/Inverse in separate Python process, compared with PostGIS geography/proj';report['metric_tolerance_m']=.000002;(run/'metric-results.json').write_text(json.dumps(metric,indent=2)+'\n')
  sql('benchmark-fixtures',"CREATE TABLE topology_probe.sample(id int PRIMARY KEY,geom geometry(Geometry,4326));INSERT INTO topology_probe.sample SELECT i*30+j,ST_MakeEnvelope(77+i*.002,12+j*.002,77+i*.002+.001,12+j*.002+.001,4326) FROM generate_series(0,29)i CROSS JOIN generate_series(0,29)j;INSERT INTO topology_probe.sample VALUES(900,ST_Collect(ST_MakeEnvelope(77,13,77.01,13.01,4326),ST_MakeEnvelope(77.02,13,77.03,13.01,4326))),(901,ST_Difference(ST_Buffer(ST_SetSRID(ST_Point(77,14),4326),.01,64),ST_Buffer(ST_SetSRID(ST_Point(77,14),4326),.003,32)));CREATE INDEX sample_geom ON topology_probe.sample USING gist(geom);ANALYZE topology_probe.sample;")
  report['sample_counts']=scalar('sample-counts',"SELECT jsonb_build_object('rows',count(*),'vertices',sum(ST_NPoints(geom))) FROM topology_probe.sample")
  # A process restart resets PostgreSQL shared buffers. Host/VM disk cache is NOT evicted.
  call('restart-own-db',['docker','restart',name]);wait('restart-ready-')
  query='SELECT count(*) FROM topology_probe.sample WHERE geom && ST_MakeEnvelope(77.0095,12.0095,77.0195,12.0195,4326) AND ST_Intersects(geom,ST_MakeEnvelope(77.0095,12.0095,77.0195,12.0195,4326))'
  plans=[]
  for i in range(21):plans.append(json.loads(sql('explain-'+str(i),'EXPLAIN (ANALYZE,BUFFERS,FORMAT JSON) '+query)))
  counts=scalar('candidate-counts',"SELECT jsonb_build_object('bbox_candidates',count(*),'exact_matches',count(*) FILTER(WHERE ST_Intersects(geom,ST_MakeEnvelope(77.0095,12.0095,77.0195,12.0195,4326)))) FROM topology_probe.sample WHERE geom && ST_MakeEnvelope(77.0095,12.0095,77.0195,12.0195,4326)")
  if counts!={'bbox_candidates':25,'exact_matches':25}:raise ValueError('Independent grid counts mismatch')
  warm=[p[0]['Execution Time'] for p in plans[1:]]
  benchmark={'query':query,'first_after_database_restart':plans[0],'warm_execution_ms':warm,'warm_distribution_ms':{'min':min(warm),'median':statistics.median(warm),'p95_nearest_rank':sorted(warm)[18],'max':max(warm)},'warm_plans':plans[1:],'counts':counts,'cache_scope':'First after database process restart; PostgreSQL shared buffers reset. OS/VM disk cache not evicted, so not a physical cold-disk claim.','workload':'900 self-authored grid polygons plus a multipart and a dense polygon with a hole. Complexity is a tiny engineering sample; no national capacity extrapolation.'}
  (run/'benchmark.json').write_text(json.dumps(benchmark,indent=2)+'\n');report['benchmark']={k:v for k,v in benchmark.items() if k not in ['warm_plans','first_after_database_restart']};report['versions']=scalar('versions',"SELECT jsonb_build_object('postgres',version(),'postgis',PostGIS_Full_Version())")
  size,_=call('database-disk-bytes',['docker','exec',name,'du','-sb','/var/lib/postgresql']);report['actual_database_directory_bytes']=int(size.split()[0]);report['outcome']='passed_bounded_topology_geodesy_and_query_measurement'
 except Exception as exc:errors.append(type(exc).__name__+': '+str(exc));report['outcome']='failed'
 finally:
  if created:
   actual,_=call('verify-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p02.run"}}',name],required=False)
   if actual.strip()==rid:
    _,code=call('cleanup-own-db',['docker','rm','--force','--volumes',name],required=False)
    if code:errors.append('Owned fixture cleanup failed')
   else:errors.append('Owned fixture label mismatch')
  if volume_created:
   actual,_=call('verify-volume-owner',['docker','volume','inspect','--format','{{index .Labels "mapsservice.p02.run"}}',volume],required=False)
   if actual.strip()==rid:
    _,code=call('cleanup-own-volume',['docker','volume','rm',volume],required=False)
    if code:errors.append('Owned volume cleanup failed')
   else:errors.append('Owned volume label mismatch')
  (runtime/'db.env').unlink(missing_ok=True)
  report['finished_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'config/contracts/geospatial.v1.json',ROOT/'config/technology/P02-candidates.json',*list((ROOT/'experiments/P02/topology').iterdir())] if p.is_file()};report['artifacts_sha256']={p.name:sha(p) for p in run.iterdir() if p.is_file()};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({'evidence':str(run.relative_to(ROOT)),'outcome':report['outcome'],'errors':errors},indent=2));return bool(errors)
if __name__=='__main__':raise SystemExit(main())
