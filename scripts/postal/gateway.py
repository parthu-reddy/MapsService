#!/usr/bin/env python3
"""Validate the public postal matcher with the pinned Caddy binary."""
from pathlib import Path
import datetime as dt,hashlib,json,subprocess,sys,secrets
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 run=ROOT/'evidence/P07/gateway'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True);errors=[];commands=[]
 image=json.loads((ROOT/'config/toolchain/stack-images.json').read_text())['gateway'];name='maps-postal-config-'+secrets.token_hex(6)
 files=[Path(__file__),ROOT/'deploy/Caddyfile.production.example',ROOT/'config/toolchain/stack-images.json'];inputs={str(p.relative_to(ROOT)):sha(p) for p in files}
 argv=['docker','run','--rm','--name',name,'--label','mapsservice.postal.config='+name,'--pull','never','--network','none','--read-only','--memory','64m','--cpus','.5','--pids-limit','32','--cap-drop','ALL','--cap-add','NET_BIND_SERVICE','--security-opt','no-new-privileges:true','--env','MAPS_PUBLIC_HOST=postal.example.test','--mount','type=bind,src='+str(ROOT/'deploy/Caddyfile.production.example')+',dst=/etc/caddy/Caddyfile,readonly',image,'caddy','validate','--config','/etc/caddy/Caddyfile','--adapter','caddyfile']
 try:
  p=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True,timeout=30);(run/'validate.stdout').write_text(p.stdout);(run/'validate.stderr').write_text(p.stderr);commands.append(dict(argv=argv,exit_code=p.returncode))
  if p.returncode:errors.append('Caddy validation failed')
 except subprocess.TimeoutExpired:errors.append('Caddy validation timed out')
 finally:
  owner=subprocess.run(['docker','inspect','--format','{{index .Config.Labels "mapsservice.postal.config"}}',name],cwd=ROOT,text=True,capture_output=True,timeout=10)
  if owner.returncode==0:
   if owner.stdout.strip()==name:subprocess.run(['docker','rm','--force',name],cwd=ROOT,capture_output=True,timeout=10)
   else:errors.append('owner mismatch; preserved')
 result=dict(status='failed' if errors else 'passed',errors=errors,commands=commands,scope='Pinned native Caddy validates the example public postal path matcher. Configuration syntax only; no ingress/request, TLS deployment or production acceptance.',inputs_sha256=inputs,artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file()})
 (run/'report.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=errors),indent=2));return bool(errors)
if __name__=='__main__':sys.exit(main())
