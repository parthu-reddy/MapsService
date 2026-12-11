#!/usr/bin/env python3
"""Disposable native PostGIS proof for encrypted Maps relay/CAS/quota persistence."""
import argparse,datetime,json,os,secrets,socket,subprocess,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--go',type=Path,default=ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go');parser.add_argument('--output',type=Path);args=parser.parse_args()
 run=args.output or ROOT/'evidence/integration/java-identity/postgres'/datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True,exist_ok=False)
 name='maps-java-relay-'+secrets.token_hex(6);password=secrets.token_hex(32);runtime_password=secrets.token_hex(32);started=False;commands=[];status='failed'
 env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOMAXPROCS='2',GOFLAGS='-mod=readonly -p=2')
 def call(tag,argv,extra=None,input=None,required=True):
  result=subprocess.run(list(map(str,argv)),cwd=ROOT,env=dict(env,**(extra or {})),input=input,capture_output=True,text=True,timeout=120)
  output=(result.stdout+result.stderr).replace(password,'[REDACTED]').replace(runtime_password,'[REDACTED]');(run/(tag+'.log')).write_text(output);commands.append(dict(name=tag,exit_code=result.returncode))
  if required and result.returncode:raise RuntimeError(tag+' failed; evidence retained')
  return result
 with tempfile.TemporaryDirectory(prefix='maps-relay-') as private:
  private=Path(private)
  with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
  image=json.loads((ROOT/'config/toolchain/stack-images.json').read_text())['postgis']
  (private/'password').write_text(password);(private/'password').chmod(0o444)
  (private/'operator').write_text(f'postgres://maps_bootstrap:{password}@127.0.0.1:{port}/maps?sslmode=disable');(private/'operator').chmod(0o600)
  (private/'spatial').write_text(f'postgres://relay_runtime:{runtime_password}@127.0.0.1:{port}/maps?sslmode=disable');(private/'spatial').chmod(0o600)
  try:
   call('build-cli',[args.go,'build','-o',private/'maps-db','./cmd/maps-db'])
   call('build-key-cli',[args.go,'build','-o',private/'maps-relay-keys','./cmd/maps-relay-keys'])
   started=True;call('start',['docker','run','--detach','--name',name,'--label','mapsservice.java-relay.owned='+name,'--pull','never','--platform','linux/arm64','--memory','384m','--memory-swap','384m','--cpus','1','--pids-limit','128','--publish',f'127.0.0.1:{port}:5432','--env','POSTGRES_USER=maps_bootstrap','--env','POSTGRES_DB=maps','--env','POSTGRES_PASSWORD_FILE=/run/secrets/password','--mount',f'type=bind,src={private}/password,dst=/run/secrets/password,readonly',image])
   deadline=time.monotonic()+30
   while call('ready',['docker','exec',name,'pg_isready','-h','127.0.0.1','-U','maps_bootstrap','-d','maps'],required=False).returncode:
    if time.monotonic()>deadline:raise RuntimeError('database readiness deadline')
    time.sleep(.2)
   for op in ['bootstrap','migrate']:call(op,[private/'maps-db','--dsn-file',private/'operator','--local-insecure',op])
   sql=f"CREATE ROLE relay_runtime LOGIN NOINHERIT PASSWORD '{runtime_password}'; GRANT maps_relay TO relay_runtime; GRANT CONNECT ON DATABASE maps TO relay_runtime;"
   call('runtime-role',['docker','exec','--interactive',name,'psql','-X','-v','ON_ERROR_STOP=1','-U','maps_bootstrap','-d','maps'],input=sql)
   # Explicit runtime SET ROLE happens in a dedicated pool hook in the test.
   call('postgres',[args.go,'test','-race','-count=1','-run','^TestJavaRelayPostgres$','-v','./internal/identity'],{'MAPS_JAVA_RELAY_TEST_DSN':str(private/'spatial'),'MAPS_RELAY_KEY_CLI':str(private/'maps-relay-keys'),'MAPS_JAVA_RELAY_TEST_OPERATOR_DSN':str(private/'operator')})
   status='passed'
  finally:
   if started:call('database-log',['docker','logs',name],required=False)
   if started:call('cleanup',['docker','rm','--force','--volumes',name],required=False)
   (run/'report.json').write_text(json.dumps(dict(status=status,image=image,commands=commands,scope=__doc__,production_ready=False),indent=2)+'\n')
 print(run/'report.json')
if __name__=='__main__':main()
