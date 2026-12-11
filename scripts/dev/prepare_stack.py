#!/usr/bin/env python3
"""Build bounded local artifacts and private configuration; never start/reset data."""
from pathlib import Path
import argparse,hashlib,json,os,re,secrets,shutil,subprocess
from lifecycle import disk_check, MIN_DISK
ROOT=Path(__file__).resolve().parents[2]
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--runtime',default='.tools/dev-stack');ap.add_argument('--base',default='/');ap.add_argument('--port',type=int,default=8785);args=ap.parse_args();runtime=(ROOT/args.runtime).resolve();runtime.relative_to(ROOT/'.tools')
 if not re.fullmatch(r'/(?:[A-Za-z0-9_-]+/)*',args.base) or not 1024<=args.port<=65535:raise ValueError('Base must be a slash-delimited path and port 1024..65535')
 for label,path in [('repository',ROOT),('runtime',runtime)]:
  check=disk_check(path,MIN_DISK)
  if not check['ok']:raise ValueError('Insufficient disk for '+label+': '+str(check['available_bytes'])+' available bytes; '+str(MIN_DISK)+' required bytes. Preserve partial work and data; free space on this filesystem, then retry.')
 runtime.mkdir(parents=True,exist_ok=True,mode=0o700);cfg=runtime/'private';cfg.mkdir(exist_ok=True,mode=0o700)
 pins=json.loads((ROOT/'config/toolchain/stack-images.json').read_text());go=str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go');env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',CGO_ENABLED='0',GOOS='linux',GOARCH='arm64',GOCACHE=str(ROOT/'.tools/go-cache'),GOPATH=str(ROOT/'.tools/go-path'),GOFLAGS='-mod=readonly')
 build=runtime/'image';build.mkdir(exist_ok=True)
 for kind in ['edge','spatial','routing','probe']:subprocess.run([go,'build','-trimpath','-buildvcs=false','-o',str(build/('maps-'+kind)),'./cmd/maps-'+kind],cwd=ROOT,env=env,check=True)
 shutil.copyfile(ROOT/'deploy/Dockerfile.app',build/'Dockerfile');digest=hashlib.sha256(b''.join((build/p).read_bytes() for p in ['Dockerfile','maps-edge','maps-spatial','maps-routing','maps-probe'])).hexdigest();image='mapsservice-foundation:'+digest[:24]
 subprocess.run(['docker','build','--network=none','--tag',image,str(build)],cwd=ROOT,env=dict(os.environ,BUILDX_CONFIG=str(ROOT/'.tools/buildx')),check=True)
 # Never replace a password or persistent configuration on repeated prepare.
 for filename in ['database_password','cache_password']:
  path=cfg/filename
  if not path.exists():path.write_text(secrets.token_hex(32)+'\n');path.chmod(0o444)
 cache=cfg/'cache.conf'
 if not cache.exists():cache.write_text('bind 0.0.0.0\nprotected-mode yes\nappendonly no\nsave ""\nmaxmemory 96mb\nmaxmemory-policy allkeys-lru\nrequirepass '+(cfg/'cache_password').read_text().strip()+'\n');cache.chmod(0o444)
 prefix=args.base.rstrip('/')
 routes='''@capabilities path /api/v1/capabilities
handle @capabilities {
 reverse_proxy edge:8780
}
@postal path /api/v1/postal-codes/*
handle @postal {
 reverse_proxy spatial:8781
}
@routes path /api/v1/routes/*
handle @routes {
 reverse_proxy routing:8782
}
@process path /healthz /readyz
handle @process {
 reverse_proxy edge:8780
}
handle /api/* {
 reverse_proxy edge:8780
}
handle /metrics {
 respond 404
}
handle {
 root * /srv
 try_files {path} /index.html
 file_server
}
'''
 if prefix:routes='redir '+prefix+' '+prefix+'/ 308\nhandle_path '+prefix+'/* {\n'+routes+'\n}\nhandle {\n respond 404\n}'
 caddy=runtime/'Caddyfile';caddy.write_text('{\n admin off\nauto_https off\n}\nhttp://:8080 {\nheader X-Content-Type-Options nosniff\n'+routes+'\n}\n')
 web=runtime/'web';subprocess.run(['npm','exec','--','vite','build','--outDir',str(web)],cwd=ROOT/'apps/web',env=dict(os.environ,MAPS_PUBLIC_BASE=args.base),check=True)
 envtext={'MAPS_APP_IMAGE':image,'MAPS_POSTGIS_IMAGE':pins['postgis'],'MAPS_POSTGIS_PLATFORM':pins['postgis_platform'],'MAPS_CACHE_IMAGE':pins['cache'],'MAPS_GATEWAY_IMAGE':pins['gateway'],'MAPS_REPO_ROOT':str(ROOT),'MAPS_RUNTIME_DIR':str(runtime),'MAPS_GATEWAY_PORT':str(args.port)}
 (runtime/'compose.env').write_text(''.join(k+'='+v+'\n' for k,v in envtext.items()));(runtime/'compose.env').chmod(0o600)
 record={'scope':'Local arm64 application and native ARM64 PostGIS images. No production deployment or data admission.','application_image':image,'application_image_content_sha256':digest,'base_path':args.base,'gateway_port':args.port,'image_pins':pins,'runtime_directory':str(runtime.relative_to(ROOT)),'retention':'Existing secret files unchanged, no data volume operation or service start.'};(runtime/'preparation.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record,indent=2))
if __name__=='__main__':main()
