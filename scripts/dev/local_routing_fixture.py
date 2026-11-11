#!/usr/bin/env python3
"""Provision bounded synthetic areas/routes/roads in the owned local stack.

First run: --retained-runtime points at the retained g4/ and corpus.json.
Later runs verify and reuse the local copy. No database wipe or password rotation.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import tempfile
import time
import uuid
from urllib.parse import urlsplit, unquote, parse_qs
import local_identity_stack as stack
from owned_process import run as owned_run, install_cancellation

ROOT=stack.ROOT
DB=stack.PROJECT+'-database-1'
COVERAGE='91000000-0000-4000-8000-000000000030'
SOURCE='a8e70c8ebb1fa5eec1ec9f3a6df1b2892fc4bfb0458bd80c6eb224d39dec4300'
VOLUME='maps-local-identity-routing-inputs'
IMAGE='maps-local-synthetic-routing:local'
_stage='ownership'
_run=uuid.uuid4().hex

def call(*args,input=None,timeout=120,env=None):
    result=owned_run(list(map(str,args)),cwd=ROOT,input=input,timeout=timeout,env=env,grace=10)
    if result.returncode:raise RuntimeError('Owned local routing operation refused')
    return result.stdout.strip()

def sql(query):
    # Disable statement/parameter output before any disposable credential DDL.
    prefix="SET log_statement='none'; SET log_min_error_statement='panic'; SET log_parameter_max_length=0; SET log_parameter_max_length_on_error=0;\n"
    return call('docker','exec','-i',DB,'psql','-X','-q','-At','-v','ON_ERROR_STOP=1','-U','maps_bootstrap','-d','maps',input=prefix+query,timeout=25)

def matching_file(path,raw,secret=False):
    """Never clobber another feature or silently rotate an active credential."""
    if path.is_symlink():raise ValueError('Regular owned fixture file required')
    if path.exists():
        if not path.is_file() or path.read_bytes()!=raw:raise ValueError('Existing fixture differs; retained for review')
        if secret and path.stat().st_mode&0o077:raise ValueError('Protected fixture file required')
        return False
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600 if secret else 0o644)
    with os.fdopen(fd,'wb') as target:target.write(raw)
    return True

def matching_json(path,value):
    if path.exists():
        if path.is_symlink() or json.loads(path.read_text())!=value:raise ValueError('Existing fixture configuration differs')
        return False
    return matching_file(path,(json.dumps(value,indent=2)+'\n').encode(),True)

def credentials(name,user,role,known_path=None):
    path=known_path or stack.PRIVATE/name
    exists=sql(f"SELECT count(*) FROM pg_catalog.pg_roles WHERE rolname='{user}'")=='1'
    if path.exists():
        if path.is_symlink() or path.stat().st_mode&0o077:raise ValueError('Protected role credential required')
        dsn=path.read_text().strip();parsed=urlsplit(dsn)
        if parsed.scheme!='postgres' or parsed.username!=user or parsed.hostname!='database' or parsed.port!=5432 or parsed.path!='/maps' or not re.fullmatch('[a-f0-9]{64}',unquote(parsed.password or '')):raise ValueError('Exact owned role credential required')
        password=unquote(parsed.password)
        query=parse_qs(parsed.query)
        roots=['/run/maps/database-ca.pem','/run/maps/routing/database-ca.pem'] if known_path else ['/run/maps/database-ca.pem']
        if not any(query=={'sslmode':['verify-full'],'sslrootcert':[root]} for root in roots):raise ValueError('Verified owned database transport required')
    elif exists:raise ValueError('Existing role has no matching owned credential; refusing rotation')
    else:
        password=secrets.token_hex(32)
        dsn=f'postgres://{user}:{password}@database:5432/maps?sslmode=verify-full&sslrootcert=/run/maps/database-ca.pem'
    if not path.exists():matching_file(path,dsn.encode(),True)
    if not exists:
        sql(f"BEGIN; CREATE ROLE {user} LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD '{password}'; GRANT {role} TO {user}; GRANT CONNECT ON DATABASE maps TO {user}; COMMIT;")
    # Existing memberships/flags must be exactly this scoped capability.
    check=sql(f"SELECT (rolcanlogin AND NOT (rolsuper OR rolinherit OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls) AND ARRAY(SELECT r.rolname::text FROM pg_catalog.pg_auth_members m JOIN pg_catalog.pg_roles r ON r.oid=m.roleid WHERE m.member=p.oid ORDER BY r.rolname)=ARRAY['{role}'])::text FROM pg_catalog.pg_roles p WHERE rolname='{user}'")
    if check!='true':raise ValueError('Existing role capability differs')
    if not path.exists():matching_file(path,dsn.encode(),True)
    return dsn

def owned_volume(volume):
    result=subprocess.run(['docker','volume','inspect',volume],capture_output=True,text=True,timeout=10)
    if result.returncode==0:
        if (json.loads(result.stdout)[0].get('Labels') or {}).get('maps.local.feature')!='routing':raise ValueError('Routing volume ownership mismatch')
    else:call('docker','volume','create','--label','maps.local.feature=routing',volume)

def analysis_inputs(inputs, config):
    # Separate point grid for route sampling; never the rendered terrain raster.
    dem={'version':1,'metadata':{'source':'owned-analytic-route-grid','date':'2026-11-07','resolution_m':450,'vertical_datum':'synthetic_reference_not_surveyed','synthetic':True},'west':77.4,'south':12.688,'step':.004,'rows':129,'cols':129,'values':[100+c*.5+r*.25 for r in range(129) for c in range(129)]}
    raw=(json.dumps(dem,separators=(',',':'))+'\n').encode()
    matching_file(inputs/'analysis-dem.json',raw,True)
    updated={**config,'analyses':True,'analysis_dem_sha256':hashlib.sha256(raw).hexdigest()}
    path=inputs/'directions.json'
    if path.exists() and not path.is_symlink() and json.loads(path.read_text())==config:
        # Explicit operator selection upgrades only the known owned configuration.
        with tempfile.NamedTemporaryFile(dir=inputs,delete=False) as target:
            target.write((json.dumps(updated,indent=2)+'\n').encode());temp=Path(target.name)
        temp.chmod(0o600);os.replace(temp,path)
    else:matching_json(path,updated)
    return updated

def main():
    global _stage
    install_cancellation();parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--retained-runtime',type=Path);parser.add_argument('--analyses',action='store_true');args=parser.parse_args()
    if os.environ.get('DOCKER_HOST') or os.environ.get('DOCKER_CONTEXT'):raise ValueError('Default local Docker required')
    if not call('docker','context','inspect','--format','{{.Endpoints.docker.Host}}').startswith('unix://') or call('docker','inspect','--format','{{index .Config.Labels "com.docker.compose.project"}}',DB)!=stack.PROJECT:raise ValueError('Owned local database required')
    values=dict(line.split('=',1) for line in (stack.RUNTIME/'compose.env').read_text().splitlines() if '=' in line and not line.startswith('#'))
    work=stack.RUNTIME/'routing-fixture';work.mkdir(mode=0o700,exist_ok=True)
    go=Path(os.environ['GOROOT'])/'bin/go';env=dict(os.environ,**stack.go_environment());native=dict(env,GOOS='linux',GOARCH='arm64')
    _stage='tools'
    for tool,platform in [('maps-graph-host',env),('maps-graph',native),('maps-probe',native)]:call(go,'build','-trimpath','-o',work/tool,'./cmd/'+('maps-graph' if tool.endswith('-host') else tool),env=platform)
    _stage='graph'
    graph=stack.RUNTIME/'routing-graph';corpus=work/'profile-corpus.json'
    if not graph.exists():
        if args.retained_runtime is None:raise ValueError('Retained synthetic graph required on first run')
        shutil.copytree(args.retained_runtime/'g4',graph)
        for path in graph.rglob('*'):path.chmod(0o755 if path.is_dir() else 0o644)
        graph.chmod(0o755)
        if hashlib.sha256((graph/'source.osm').read_bytes()).hexdigest()!=SOURCE:raise ValueError('Synthetic graph source mismatch')
        recipe=json.loads((graph/'valhalla.json').read_text());recipe['httpd']['service']['listen']='tcp://127.0.0.1:8002';(graph/'valhalla.json').write_text(json.dumps(recipe,sort_keys=True,separators=(',',':'))+'\n');(graph/'manifest.json').unlink()
        call(work/'maps-graph-host','seal','--root',graph)
        for path in graph.rglob('*'):path.chmod(0o555 if path.is_dir() else 0o444)
    manifest=json.loads(call(work/'maps-graph-host','verify','--root',graph))
    if hashlib.sha256((graph/'source.osm').read_bytes()).hexdigest()!=SOURCE or json.loads((graph/'valhalla.json').read_text())['httpd']['service']['listen']!='tcp://127.0.0.1:8002':raise ValueError('Exact loopback synthetic graph required')
    if not corpus.exists():
        source=args.retained_runtime/'corpus.json' if args.retained_runtime else stack.PRIVATE/'phase7-routing-inputs/profile-corpus.json'
        matching_file(corpus,source.read_bytes())
    _stage='scoped_roles'
    inputs=work/'inputs';inputs.mkdir(mode=0o700,exist_ok=True)
    coverage_dsn=credentials('areas-dsn','areas_local','maps_spatial')
    credentials('routing-dsn','routing_local','maps_routing')
    prior=stack.PRIVATE/'phase7-routing-inputs/selection-dsn'
    result_path=prior if prior.exists() else inputs/'result-base-dsn'
    result_dsn=credentials('selection-dsn','route_results_local','maps_route_results',result_path)
    for name,dsn in [('coverage-dsn',coverage_dsn),('selection-dsn',result_dsn)]:matching_file(inputs/name,dsn.replace('/run/maps/database-ca.pem','/run/maps/routing/database-ca.pem').encode(),True)
    matching_file(inputs/'database-ca.pem',(stack.PRIVATE/'database-ca.pem').read_bytes(),True)
    matching_file(inputs/'profile-corpus.json',corpus.read_bytes(),True)
    config={'version':1,'graph_release':manifest['graph_release'],'coverage_release':COVERAGE,'stage_selections':True,'export_road_catalog':True}
    analyses=args.analyses or values.get('MAPS_LOCAL_ANALYSES')=='synthetic-v1'
    if analyses:analysis_inputs(inputs,config)
    else:matching_json(inputs/'directions.json',config)
    matching_json(inputs/'road-catalog-input.json',json.loads((ROOT/'tests/fixtures/local-stack/road-catalog-input.json').read_text()))
    _stage='synthetic_coverage'
    sql(f"BEGIN; INSERT INTO spatial.postal_releases VALUES('{COVERAGE}','IN','synthetic','{COVERAGE}','{COVERAGE}','{COVERAGE}',false,false) ON CONFLICT DO NOTHING; INSERT INTO spatial.postal_sources VALUES('{COVERAGE}','coverage','owned-private-routing-coverage',repeat('b',64)) ON CONFLICT DO NOTHING; INSERT INTO spatial.postal_coverage VALUES('{COVERAGE}','runtime','product_supported',public.ST_Multi(public.ST_MakeEnvelope(75,10,80,15,4326))) ON CONFLICT DO NOTHING; COMMIT;")
    if sql(f"SELECT (r.source_kind='synthetic' AND r.coverage_release_id='{COVERAGE}' AND s.source_sha256=repeat('b',64) AND c.purpose='product_supported' AND public.ST_Equals(c.canonical,public.ST_Multi(public.ST_MakeEnvelope(75,10,80,15,4326))))::text FROM spatial.postal_releases r JOIN spatial.postal_sources s ON s.release_id=r.id AND s.role='coverage' JOIN spatial.postal_coverage c ON c.release_id=r.id AND c.region_id='runtime' WHERE r.id='{COVERAGE}'")!='true':raise ValueError('Existing synthetic coverage differs')
    matching_json(stack.PRIVATE/'areas-config.json',{'version':1,'mode':'synthetic','database_file':'/run/maps/areas-dsn','coverage_release':COVERAGE})
    _stage='native_image'
    stack.image_from(ROOT/'deploy/Dockerfile.routing',{'maps-graph':work/'maps-graph','maps-probe':work/'maps-probe'},IMAGE)
    owned_volume(VOLUME)
    call('docker','run','--rm','--network','none','--user','0','--mount','type=bind,src='+str(inputs)+',dst=/source,readonly','--mount','type=volume,src='+VOLUME+',dst=/target','--entrypoint','/bin/sh',IMAGE,'-c','for f in directions.json profile-corpus.json coverage-dsn selection-dsn database-ca.pem road-catalog-input.json'+(' analysis-dem.json' if analyses else '')+'; do install -o 65532 -g 65532 -m 0400 /source/$f /target/$f; done')
    updates={'MAPS_PRIVATE_AREAS_CONFIG':'/run/maps/areas-config.json','MAPS_PRIVATE_ROUTING_CONFIG':'/run/maps/routing-config.json','MAPS_SYNTHETIC_ROUTING_IMAGE':IMAGE,'MAPS_SYNTHETIC_ROUTING_GRAPH':str(graph),'MAPS_SYNTHETIC_ROUTING_INPUTS':VOLUME,'MAPS_SYNTHETIC_ROUTING_RELEASE':manifest['graph_release']}
    if analyses:updates['MAPS_LOCAL_ANALYSES']='synthetic-v1'
    lines=[line for line in (stack.RUNTIME/'compose.env').read_text().splitlines() if line.split('=',1)[0] not in updates];(stack.RUNTIME/'compose.env').write_text('\n'.join(lines)+'\n'+''.join(key+'='+value+'\n' for key,value in updates.items()))
    _stage='native_catalog'
    compose=stack.compose_command()
    if analyses:call(*compose,'up','--no-deps','--force-recreate','--detach','--wait','--wait-timeout','60',*['analysis-'+name for name in ['matrix','isochrones','match','optimise']],timeout=100)
    call(*compose,'up','--no-deps','--force-recreate','--detach','--wait','--wait-timeout','120','routing',timeout=150)
    raw=call('docker','exec',stack.PROJECT+'-routing-1','cat','/tmp/maps-native-road-catalog.json').encode();catalog=json.loads(raw);digest=hashlib.sha256(raw).hexdigest()
    for key in ['graph_release','profile_release']:
        if not re.fullmatch('[A-Za-z0-9_.:-]{1,128}',catalog[key]):raise ValueError('Native catalog identity invalid')
    if catalog['graph_release']!=manifest['graph_release'] or catalog['source_sha256']!=SOURCE:raise ValueError('Native catalog source mismatch')
    road='71000000-0000-4000-8000-000000000001';owner='11111111-1111-4111-8111-111111111111'
    sql(f"BEGIN; INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES('urn:owned-private-routing-operator','{owner}','editor',true) ON CONFLICT DO NOTHING; INSERT INTO routing.resource_authorities(id,kind,owner_issuer,owner_subject) VALUES('{road}','road','urn:owned-private-routing-operator','{owner}') ON CONFLICT DO NOTHING; INSERT INTO routing.road_assets(id,label) VALUES('{road}','Synthetic integration road') ON CONFLICT DO NOTHING; INSERT INTO routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256,canonical_document) VALUES('{catalog['graph_release']}','{catalog['profile_release']}','{digest}',decode('{raw.hex()}','hex')) ON CONFLICT DO NOTHING; COMMIT;")
    if sql(f"SELECT (catalog_sha256='{digest}' AND canonical_document=decode('{raw.hex()}','hex'))::text FROM routing.road_graph_catalogs WHERE graph_release='{catalog['graph_release']}' AND profile_release='{catalog['profile_release']}'")!='true':raise ValueError('Existing registered catalog differs')
    if sql(f"SELECT (r.kind='road' AND r.owner_issuer='urn:owned-private-routing-operator' AND r.owner_subject='{owner}' AND a.label='Synthetic integration road')::text FROM routing.resource_authorities r JOIN routing.road_assets a ON a.id=r.id WHERE r.id='{road}'")!='true':raise ValueError('Existing synthetic road identity differs')
    matching_json(stack.PRIVATE/'routing-config.json',{'version':1,'mode':'synthetic','database_file':'/run/maps/routing-dsn','catalog':{'graph_release':catalog['graph_release'],'profile_release':catalog['profile_release'],'catalog_sha256':digest,'source_manifest_file':'/run/maps/routing-source-manifest.json'}})
    matching_file(stack.PRIVATE/'routing-source-manifest.json',(graph/'source-manifest.json').read_bytes(),True)
    _stage='private_edge'
    call(*compose,'up','--no-deps','--force-recreate','--exit-code-from','secrets-init','secrets-init')
    call(*compose,'up','--no-deps','--force-recreate','--detach','--wait','--wait-timeout','60','edge',timeout=90)
    receipt={'status':'passed','synthetic':True,'production_admitted':False,'database_wiped':False,'credentials_rotated':False,'graph_release':manifest['graph_release'],'source_sha256':SOURCE,'catalog_sha256':digest,'image_id':call('docker','image','inspect','--format','{{.Id}}',IMAGE),'inputs_sha256':{str(path.relative_to(ROOT)):hashlib.sha256(path.read_bytes()).hexdigest() for path in [Path(__file__),ROOT/'deploy/compose.synthetic-routing.json',ROOT/'tests/fixtures/local-stack/road-catalog-input.json',corpus,graph/'manifest.json']}}
    (work/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('Local synthetic areas, directions, saved routes and roads ready.')

if __name__=='__main__':
    started=time.monotonic()
    try:main()
    except BaseException as error:
        folder=stack.RUNTIME/'routing-attempts';folder.mkdir(exist_ok=True)
        record={'operation':'local_routing_setup','stage':_stage,'run_id':_run,'elapsed_ms':round((time.monotonic()-started)*1000),'cause':type(error).__name__,'status':'failed'}
        (folder/(_run+'.json')).write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record));raise SystemExit(1)
