#!/usr/bin/env python3
"""Configure the existing spatial service with a sealed tiny synthetic index.

Requires the owned local identity/routing/postal stack. A first run takes
--retained-runtime pointing at the retained candidate/ and acquired/ directories.
Subsequent runs reuse the verified local copy without importing or wiping data.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import uuid

import local_identity_stack as stack
from owned_process import run as owned_run, install_cancellation


ROOT=stack.ROOT
IMAGE=stack.PROJECT+'-discovery:local'
FILES=['plan.json','manifest.json','index.dump','source.osm','source-manifest.json','osm-config.json','config.json']
_stage='ownership'
_run=uuid.uuid4().hex

def call(*args,input=None,timeout=120,env=None):
    started=time.monotonic()
    if input is not None:raise ValueError('Unexpected fixture stdin')
    completed=owned_run(list(map(str,args)),cwd=ROOT,timeout=timeout,env=env,grace=10)
    result=subprocess.CompletedProcess(completed.args,completed.returncode,completed.stdout.encode(),completed.stderr.encode())
    if result.returncode:
        diagnostic=None
        for line in result.stderr.decode(errors='replace').splitlines():
            try:value=json.loads(line)
            except ValueError:continue
            if value.get('operation') in ['public_spatial_startup','local_discovery_seed']:
                diagnostic={k:value[k] for k in ['operation','stage','cause','run_id','elapsed_ms'] if k in value}
        record={'operation':'local_discovery_setup','stage':_stage,'run_id':_run,'elapsed_ms':round((time.monotonic()-started)*1000),'cause':'command_refused','exit_code':result.returncode,'native':diagnostic}
        folder=stack.RUNTIME/'discovery/failures';folder.mkdir(parents=True,exist_ok=True)
        (folder/(_run+'.json')).write_text(json.dumps(record,indent=2)+'\n')
        raise RuntimeError('Owned local discovery operation refused')
    return result.stdout


def native_recipe(source):
    boundary='exec runuser -u nominatim -- nominatim serve --server 127.0.0.1:8080 --threads 1'
    if source.count(boundary)!=1:raise ValueError('Native recipe changed; review its entry point')
    source=source.replace(boundary,'exec runuser -u nominatim -- python3 /native.py')
    boundary='pg_ctlcluster 16 main start -o "$startup_options"'
    if source.count(boundary)!=1:raise ValueError('Native PostgreSQL startup changed')
    return source.replace(boundary,"startup_options+=' -c log_min_error_statement=panic -c log_parameter_max_length=0 -c log_parameter_max_length_on_error=0'\n"+boundary)

def main():
    global _stage
    install_cancellation()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--retained-runtime',type=Path)
    parser.add_argument('--nominatim-image',help='build on this image, already here, instead of the pinned one')
    args=parser.parse_args()
    if os.environ.get('DOCKER_HOST') or os.environ.get('DOCKER_CONTEXT'):raise ValueError('Default local Docker required')
    endpoint=call('docker','context','inspect','--format','{{.Endpoints.docker.Host}}').decode().strip()
    owner=call('docker','inspect','--format','{{index .Config.Labels "com.docker.compose.project"}}',stack.PROJECT+'-database-1').decode().strip()
    if not endpoint.startswith('unix://') or owner!=stack.PROJECT:raise ValueError('Owned local Maps database required')
    values=dict(line.split('=',1) for line in (stack.RUNTIME/'compose.env').read_text().splitlines() if '='in line and not line.startswith('#'))
    postal=values.get('MAPS_SYNTHETIC_POSTAL_RELEASE','')
    if not re.fullmatch(r'[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}',postal):raise ValueError('Prepare the local postal fixture first')
    run_id=_run
    work=stack.RUNTIME/'discovery';work.mkdir(exist_ok=True)
    tools=work/'tools';tools.mkdir(exist_ok=True)
    go=Path(os.environ['GOROOT'])/'bin/go'
    env=dict(os.environ,**stack.go_environment())
    call(go,'build','-trimpath','-o',tools/'verify-index','./cmd/maps-search-index',env=env)
    target=work/'candidate'
    acquired=work/'acquired'
    if not target.exists():
        if args.retained_runtime is None:raise ValueError('First setup requires the retained synthetic index runtime')
        source=args.retained_runtime.resolve()
        verified=json.loads(call(tools/'verify-index','verify','--root',source/'candidate'))
        expected=hashlib.sha256((ROOT/'tests/fixtures/discovery/owned.osm').read_bytes()).hexdigest()
        if verified['inputs_sha256']['source.osm']!=expected:raise ValueError('Retained source differs from the fixed fixture')
        target.mkdir();acquired.mkdir()
        for name in FILES:shutil.copyfile(source/'candidate'/name,target/name)
        manifest=json.loads((source/'acquired/source-manifest.json').read_text())
        uri=manifest['original_object_uri']
        if not manifest.get('synthetic') or not re.fullmatch(r'data/originals/sha256/[a-f0-9]{2}/[a-f0-9]{64}/original',uri):raise ValueError('Synthetic bounded acquisition required')
        for name in ['source-manifest.json','osm-config.json',uri]:
            dest=acquired/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source/'acquired'/name,dest)
        for folder in [target,acquired]:
            for p in folder.rglob('*'):p.chmod(0o755 if p.is_dir() else 0o444)
            folder.chmod(0o755)
    _stage='verify_index'
    manifest=json.loads(call(tools/'verify-index','verify','--root',target))
    expected=hashlib.sha256((ROOT/'tests/fixtures/discovery/owned.osm').read_bytes()).hexdigest()
    if manifest['inputs_sha256']['source.osm']!=expected:raise ValueError('Local source mismatch')
    release=str(uuid.uuid5(uuid.NAMESPACE_URL,'maps-local-discovery:'+manifest['index_release']+':'+postal))
    native=dict(env,GOOS='linux',GOARCH='arm64')
    call(go,'build','-trimpath','-o',tools/'maps-discovery','./cmd/maps-discovery',env=native)
    call(go,'build','-trimpath','-o',tools/'maps-probe','./cmd/maps-probe',env=native)
    # The operator binary runs only inside the owned Maps database namespace.
    _stage='seed'
    remote='/tmp/maps-discovery-seed-'+run_id
    try:
        call('docker','exec',stack.PROJECT+'-database-1','mkdir',remote)
        for path,name in [(tools/'maps-discovery','seed'),(acquired,'acquired'),(target,'candidate')]:
            call('docker','cp',path,stack.PROJECT+'-database-1:'+remote+'/'+name)
        binding=json.loads(call('docker','exec','--env','MAPS_LOCAL_DISCOVERY=owned-local',stack.PROJECT+'-database-1',remote+'/seed','seed-local',remote+'/acquired',remote+'/candidate',release,postal))
    finally:call('docker','exec',stack.PROJECT+'-database-1','rm','-rf','--',remote)
    config={'version':1,'mode':'synthetic','database_file':'/run/maps/routing/coverage-dsn','index_root':'/candidate','index_release':manifest['index_release'],'discovery_release':release,'postal_release':postal,'binding':binding}
    config_file=work/'discovery.json'
    _stage='configuration'
    if config_file.exists():
        if json.loads(config_file.read_text())!=config:raise ValueError('Existing local discovery binding differs; retained for review')
    else:
        config_file.write_text(json.dumps(config,indent=2)+'\n');config_file.chmod(0o400)
    recipe=work/'native-init.sh';recipe.write_text(native_recipe((ROOT/'scripts/searchindex/native.sh').read_text()))
    _stage='image'
    dockerfile=ROOT/'deploy/Dockerfile.discovery'
    if args.nominatim_image:
        recipe_lines=dockerfile.read_text().splitlines()
        if not recipe_lines[0].startswith('FROM '):raise ValueError('Discovery image base changed')
        dockerfile=work/'Dockerfile';dockerfile.write_text('\n'.join(['FROM '+args.nominatim_image,*recipe_lines[1:]])+'\n')
    stack.image_from(dockerfile,{'maps-discovery':tools/'maps-discovery','maps-probe':tools/'maps-probe','native-init.sh':recipe,'native.py':ROOT/'scripts/discovery/native.py','discovery.sh':ROOT/'deploy/local/discovery.sh'},IMAGE)
    _stage='credential_volume'
    volume=stack.PROJECT+'-discovery-inputs'
    check=subprocess.run(['docker','volume','inspect',volume],capture_output=True)
    if check.returncode==0:
        if (json.loads(check.stdout)[0].get('Labels')or{}).get('maps.local.feature')!='discovery':raise ValueError('Discovery volume ownership mismatch')
    else:call('docker','volume','create','--label','maps.local.feature=discovery',volume)
    call('docker','run','--rm','--network','none','--user','0','--mount','type=volume,src='+values['MAPS_SYNTHETIC_POSTAL_INPUTS']+',dst=/reader,readonly','--mount','type=bind,src='+str(config_file)+',dst=/discovery.json,readonly','--mount','type=volume,src='+volume+',dst=/target','--entrypoint','/bin/sh',values['MAPS_POSTGIS_IMAGE'],'-c','install -o 33 -g 33 -m 0400 /reader/coverage-dsn /target/coverage-dsn && install -o 33 -g 33 -m 0400 /reader/database-ca.pem /target/database-ca.pem && install -o 33 -g 33 -m 0400 /discovery.json /target/discovery.json && test ! -e /target/selection-dsn')
    updates={'MAPS_SYNTHETIC_DISCOVERY_RELEASE':release,'MAPS_LOCAL_DISCOVERY_IMAGE':IMAGE,'MAPS_LOCAL_DISCOVERY_ROOT':str(target),'MAPS_LOCAL_DISCOVERY_INPUTS':volume}
    lines=[line for line in (stack.RUNTIME/'compose.env').read_text().splitlines() if line.split('=',1)[0] not in updates]
    (stack.RUNTIME/'compose.env').write_text('\n'.join(lines)+'\n'+''.join(k+'='+v+'\n' for k,v in updates.items()))
    _stage='start_spatial'
    args=stack.compose_command()
    overlay=ROOT/'deploy/compose.local-discovery.json'
    if overlay not in args:args+=['--file',overlay]
    image_id=call('docker','image','inspect','--format','{{.Id}}',IMAGE).decode().strip()
    running=subprocess.run(['docker','inspect','--format','{{.Image}} {{if .State.Health}}{{.State.Health.Status}}{{end}}',stack.PROJECT+'-spatial-1'],capture_output=True,text=True)
    reused=running.returncode==0 and running.stdout.strip()==image_id+' healthy'
    if not reused:call(*args,'up','--no-deps','--force-recreate','--detach','--wait','--wait-timeout','120','spatial',timeout=150)
    receipt={'status':'passed','reused_running':reused,'synthetic':True,'production_admitted':False,'index_release':manifest['index_release'],'snapshot_sha256':manifest['snapshot_sha256'],'binding':binding,'operator_scratch_removed':True,'image_id':call('docker','image','inspect','--format','{{.Id}}',IMAGE).decode().strip()}
    (work/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print('Local synthetic discovery and postal spatial service ready.')

if __name__=='__main__':
    started=time.monotonic()
    try:main()
    except Exception as error:
        print(json.dumps({'operation':'local_discovery_setup','stage':_stage,'elapsed_ms':round((time.monotonic()-started)*1000),'cause':type(error).__name__,'run_id':uuid.uuid4().hex}),file=__import__('sys').stderr)
        raise SystemExit(1)
