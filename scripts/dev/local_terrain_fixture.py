#!/usr/bin/env python3
"""Prepare the bounded owned analytic elevation grid; no real DEM admission."""
from pathlib import Path
import hashlib
import json
import math
import os
import struct
import shutil
import time
import uuid
import local_identity_stack as stack
from local_routing_fixture import matching_file,matching_json
from owned_process import run as owned_run,install_cancellation

def call(*args,timeout=120):
 result=owned_run(list(map(str,args)),cwd=stack.ROOT,timeout=timeout,grace=10)
 if result.returncode:raise RuntimeError('Owned terrain operation refused')
 return result.stdout.strip()

def grid():
 rows=columns=257;west,north,step=77.4,13.2,.002
 data=bytearray()
 for row in range(rows):
  for column in range(columns):
   lon,lat=west+column*step,north-row*step
   data.extend(struct.pack('<f',900+180*math.sin((lon-77.596)*350)*math.cos((lat-12.974)*350)))
 source='Owned analytic elevation grid v1: 900+180*sin((lon-77.596)*350)*cos((lat-12.974)*350); W77.4 N13.2 step.002 rows257 cols257'
 manifest={'version':'wgs84-north-first-f32le-v1','original_source_sha256':hashlib.sha256(source.encode()).hexdigest(),'data_sha256':hashlib.sha256(data).hexdigest(),'rows':rows,'columns':columns,'west_sample_longitude':west,'north_sample_latitude':north,'sample_step_degrees':step,'metadata':{'dem_release':'','source':'Owned analytic elevation fixture','source_date':'2026-11-06','vertical_datum':'Owned synthetic reference','attribution':'Owned mathematical heights; no geographic accuracy claim','height_model':'synthetic','resolution_m':225,'native_maxzoom':14,'synthetic':True}}
 return bytes(data),(json.dumps(manifest,sort_keys=True,separators=(',',':'))+'\n').encode()

def main():
 install_cancellation()
 if os.environ.get('DOCKER_HOST') or os.environ.get('DOCKER_CONTEXT'):raise ValueError('Default local Docker required')
 if not call('docker','context','inspect','--format','{{.Endpoints.docker.Host}}').startswith('unix://') or call('docker','inspect','--format','{{index .Config.Labels "com.docker.compose.project"}}',stack.PROJECT+'-database-1')!=stack.PROJECT:raise ValueError('Owned local stack required')
 target=stack.PRIVATE/'terrain';target.mkdir(mode=0o700,exist_ok=True)
 data,manifest=grid();digest=hashlib.sha256(manifest).hexdigest()
 matching_file(target/'raster.f32',data,True);matching_file(target/'manifest.json',manifest,True)
 matching_json(target/'config.json',{'version':1,'mode':'synthetic','manifest_sha256':digest})
 env=stack.RUNTIME/'compose.env';lines=[line for line in env.read_text().splitlines() if not line.startswith('MAPS_TERRAIN_CONFIG=')]
 env.write_text('\n'.join(lines)+'\nMAPS_TERRAIN_CONFIG=/run/maps/terrain/config.json\n')
 template=(stack.ROOT/'deploy/Caddyfile.production.example').read_bytes();current=stack.RUNTIME/'Caddyfile'
 if current.read_bytes() not in [template,template.replace(b'api/|terrain/|',b'api/|')]:raise ValueError('Customized local proxy retained; review terrain path wiring')
 shutil.copyfile(stack.ROOT/'deploy/Caddyfile.production.example',current)
 compose=stack.compose_command();call(*compose,'up','--no-deps','--force-recreate','--exit-code-from','secrets-init','secrets-init')
 call(*compose,'up','--no-deps','--force-recreate','--detach','--wait','--wait-timeout','60','edge','proxy',timeout=90)
 stack.web()
 receipt={'status':'passed','synthetic':True,'production_admitted':False,'source_sha256':json.loads(manifest)['original_source_sha256'],'manifest_sha256':digest,'data_sha256':hashlib.sha256(data).hexdigest(),'grid_bytes':len(data),'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
 (stack.RUNTIME/'terrain-fixture.json').write_text(json.dumps(receipt,indent=2)+'\n');print('Local owned synthetic elevation grid ready.')

if __name__=='__main__':
 started=time.monotonic();run=uuid.uuid4().hex
 try:main()
 except BaseException as error:
  record={'operation':'local_terrain_setup','stage':'setup','run_id':run,'elapsed_ms':round((time.monotonic()-started)*1000),'cause':type(error).__name__,'status':'failed'}
  folder=stack.RUNTIME/'terrain-attempts';folder.mkdir(exist_ok=True);(folder/(run+'.json')).write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record));raise SystemExit(1)
