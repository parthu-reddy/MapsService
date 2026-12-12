#!/usr/bin/env python3
"""Build the small offline exporter against the pinned native SDK, with receipts."""
from pathlib import Path
import datetime as dt,hashlib,json,secrets,shlex,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import install_cancellation,run
def sha(p):
 with p.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def main():
 install_cancellation();rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P10/native-sdk-build'/rid;runtime=ROOT/'.tools/P10/native-sdk'/rid;out.mkdir(parents=True);runtime.mkdir(parents=True);lock=ROOT/'config/toolchain/native-road-sdk.json';config=json.loads(lock.read_text());source=ROOT/'tools/native-road-inventory/main.cc';name='maps-native-sdk-'+secrets.token_hex(5);started=time.monotonic();owned=False
 report=dict(status='running',image=config['image'],engine_identity=config['engine_identity'],runtime_directory=str(runtime.relative_to(ROOT)),source_sha256=sha(source),commands=[],errors=[],scope=config['scope'])
 def save(): (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 save()
 try:
  if config['version']!=1 or config['standard']!='c++20' or len(config['packages'])!=8:raise ValueError('sdk_lock_invalid')
  packages=' '.join(shlex.quote(n+'='+v)for n,v in sorted(config['packages'].items()))
  script="set -eu\napt-get update -qq\nDEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "+packages+"\nmkdir /output/packages\ncd /output/packages\napt-get download "+packages+"\nsha256sum *.deb > /output/package-download-sha256.txt\ncd /\ndpkg-query -W -f='${Package} ${Version}\\n' > /output/packages.txt\ng++ --version > /output/compiler.txt\ng++ -std=c++20 -O1 -DNDEBUG -ffile-prefix-map=/source=. -I/usr/local/include -I/usr/local/include/valhalla/third_party /source/main.cc -o /output/native-road-inventory /usr/local/lib/libvalhalla.a -lprotobuf-lite -lcurl -lz -lsqlite3 -llz4 -lpthread\nsha256sum /usr/local/lib/libvalhalla.a > /output/engine-sdk-sha256.txt\n"
  argv=['docker','run','--name',name,'--label','mapsservice.native_sdk.owner='+rid,'--platform','linux/arm64','--pull','never','--memory','1g','--memory-swap','1g','--cpus','1','--pids-limit','128','--security-opt','no-new-privileges:true','--mount','type=bind,src='+str(source.parent)+',dst=/source,readonly','--mount','type=bind,src='+str(runtime)+',dst=/output','--entrypoint','/bin/sh',config['image'],'-c',script];owned=True
  p=run(argv,cwd=ROOT,timeout=480,grace=10);(out/'build.stdout').write_text(p.stdout);(out/'build.stderr').write_text(p.stderr);report['commands'].append(dict(argv=argv,exit_code=p.returncode,elapsed_seconds=time.monotonic()-started));report['exit_code']=p.returncode
  if p.returncode:raise ValueError('sdk_build_failed')
  if sha(source)!=report['source_sha256']:raise ValueError('source_drift')
  report['outputs_sha256']={str(p.relative_to(runtime)):sha(p) for p in runtime.rglob('*')if p.is_file()}
  report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in [source,lock,Path(__file__),ROOT/'scripts/dev/owned_process.py']}
  # Verified successful disposable package downloads are removed; retain their
  # independent hashes, compiler/package inventory, SDK hash and pinned binary.
  removed=[]
  for p in (runtime/'packages').glob('*.deb'):
   if sha(p)!=report['outputs_sha256'][str(p.relative_to(runtime))]:raise ValueError('download_hash_changed')
   removed.append(dict(path=str(p.relative_to(runtime)),sha256=sha(p),bytes=p.stat().st_size));p.unlink()
  (out/'successful-download-cleanup.json').write_text(json.dumps(removed,indent=2)+'\n')
  report['disposable_package_hashes']={r['path']:r['sha256']for r in removed}
  report['outputs_sha256']={n:h for n,h in report['outputs_sha256'].items()if not n.startswith('packages/')};report['status']='passed'
 except BaseException as e:report['status']='failed';report['errors'].append(str(e)if isinstance(e,ValueError)else type(e).__name__)
 finally:
  if owned:
   p=subprocess.run(['docker','inspect','--format','{{index .Config.Labels "mapsservice.native_sdk.owner"}}',name],capture_output=True,text=True,timeout=10)
   if p.returncode==0 and p.stdout.strip()==rid:
    q=subprocess.run(['docker','rm','-f',name],capture_output=True,text=True,timeout=15)
    if q.returncode:report['status']='failed';report['errors'].append('owned_cleanup_failed')
  report.update(elapsed_seconds=time.monotonic()-started,artifacts_sha256={str(p.relative_to(out)):sha(p)for p in out.rglob('*')if p.is_file() and p!=out/'report.json'});save()
 print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=report['errors'])),flush=True);return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())
