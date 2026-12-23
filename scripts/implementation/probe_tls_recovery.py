#!/usr/bin/env python3
"""Own a disposable HTTPS/Compose fixture; preserve failure and recovery evidence."""
from pathlib import Path
import datetime, hashlib, json, os, secrets, subprocess

ROOT = Path(__file__).resolve().parents[2]

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    rid = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run = ROOT/'evidence/P03/tls-recovery'/rid
    run.mkdir(parents=True)
    runtime = ROOT/'.tools/P03/tls-probe'
    project = 'maps-p03-tls-'+secrets.token_hex(5)
    sentinel = project+'-independent-sentinel'
    label = 'mapsservice.p03.run='+rid
    env = dict(os.environ, BUILDX_CONFIG=str(ROOT/'.tools/buildx'))
    commands, errors = [], []
    report = dict(run_id=rid, started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  commands=commands, errors=errors, compose_project=project,
                  scope='Local HTTPS, network isolation, missing-release safety and infrastructure restart/persistence. No ready identity/data stack, public ACME, browser or production acceptance.',
                  production_ready=False)
    started = volume_created = False

    def call(name, argv, required=True, timeout=120):
        try:
            p = subprocess.run(argv, cwd=ROOT, env=env, text=True, capture_output=True, timeout=timeout)
            out, err, code = p.stdout, p.stderr, p.returncode
        except subprocess.TimeoutExpired as exc:
            out = exc.stdout.decode() if isinstance(exc.stdout, bytes) else exc.stdout or ''
            err, code = 'Timed out', 124
        (run/(name+'.stdout')).write_text(out)
        (run/(name+'.stderr')).write_text(err)
        commands.append(dict(name=name, argv=argv, exit_code=code))
        if code and required:
            raise RuntimeError(name+' failed; retained logs')
        return out, code

    client = json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
    base = ['docker', 'compose', '--project-name', project, '--file', str(run/'compose.json'), '--env-file', str(runtime/'compose.env')]
    def isolated(name, script, network='none', mounts=()):
        path = run/(name+'.py'); path.write_text(script)
        argv = ['docker', 'run', '--rm', '--label', label, '--network', network, '--platform', 'linux/arm64', '--memory', '128m', '--cpus', '.5', '--read-only', '--cap-drop', 'ALL']
        for mount in mounts:
            argv += ['--mount', mount]
        return call(name, argv+['--mount', 'type=bind,src='+str(path)+',dst=/client.py,readonly', client, 'python3', '/client.py'])

    try:
        endpoint, _ = call('docker-local', ['docker', 'context', 'inspect', '--format', '{{.Endpoints.docker.Host}}'])
        if not endpoint.strip().startswith('unix://'):
            raise ValueError('Local Unix Docker required')
        call('prepare', ['python3', 'scripts/dev/prepare_stack.py', '--runtime', str(runtime.relative_to(ROOT)), '--base', '/maps-service/', '--port', '8786'], timeout=180)
        config = (runtime/'Caddyfile').read_text().replace('auto_https off', 'auto_https disable_redirects\nskip_install_trust\nservers {\n strict_sni_host on\n}').replace('http://:8080 {', 'https://maps.test:8443 {\ntls internal')
        config += '\nhttp://:8080 {\n redir https://maps.test:8443{uri} 308\n}\n'
        (runtime/'TlsCaddyfile').write_text(config)
        compose = json.loads((ROOT/'deploy/compose.json').read_text())
        gateway = compose['services']['gateway']
        gateway['ports'] = ['127.0.0.1::8443']
        gateway['networks'] = {'ingress': {'aliases': ['maps.test']}, 'app': {}}
        gateway['volumes'][0] = str(runtime/'TlsCaddyfile')+':/etc/caddy/Caddyfile:ro'
        (run/'compose.json').write_text(json.dumps(compose, indent=2)+'\n')
        call('sentinel-create', ['docker', 'volume', 'create', '--label', label, sentinel]); volume_created=True
        marker = secrets.token_hex(20)
        isolated('sentinel-write', "from pathlib import Path;Path('/sentinel/value').write_text('"+marker+"')", mounts=['type=volume,src='+sentinel+',dst=/sentinel'])
        started = True
        call('start', base+['up', '--detach', '--wait', '--wait-timeout', '80'], timeout=160)
        cid, _ = call('gateway-id', base+['ps', '--quiet', 'gateway'])
        # Only the CA's public certificate is exported. Keys remain in disposable tmpfs.
        call('wait-public-ca', base+['exec', '--no-TTY', 'gateway', 'sh', '-c', 'for n in 1 2 3 4 5 6 7 8 9 10; do test ! -r /data/caddy/pki/authorities/local/root.crt || exit 0; sleep 1; done; exit 1'], timeout=15)
        public_ca, _ = call('public-ca', base+['exec', '--no-TTY', 'gateway', 'cat', '/data/caddy/pki/authorities/local/root.crt'])
        (run/'root-public.crt').write_text(public_ca)
        addresses = {}
        for service in ['database', 'cache', 'edge', 'spatial', 'routing']:
            cid, _ = call(service+'-id', base+['ps', '--quiet', service])
            raw, _ = call(service+'-network', ['docker', 'inspect', '--format', '{{json .NetworkSettings}}', cid.strip()])
            net = json.loads(raw)
            if any(value for value in (net['Ports'] or {}).values()):
                raise ValueError(service+' must not publish ports')
            addresses[service] = [row['IPAddress'] for row in net['Networks'].values()]
        (run/'private-addresses.json').write_text(json.dumps(addresses, indent=2)+'\n')
        script = '''import json,re,socket,ssl,urllib.request,urllib.error
ctx=ssl.create_default_context(cafile='/proof/root-public.crt')
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):return None
opener=urllib.request.build_opener(NoRedirect,urllib.request.HTTPSHandler(context=ctx))
def request(path,host=None,body=None,headers=None):
 req=urllib.request.Request('https://maps.test:8443'+path,data=body,headers=headers or {})
 if host:req.add_header('Host',host)
 try:
  with opener.open(req,timeout=8) as r:return r.status,dict(r.headers),r.read(1000000).decode()
 except urllib.error.HTTPError as e:return e.code,dict(e.headers),e.read(1000000).decode()
with socket.create_connection(('maps.test',8443),timeout=8) as sock:
 with ctx.wrap_socket(sock,server_hostname='maps.test') as tls:
  cert=tls.getpeercert();assert ('DNS','maps.test') in cert['subjectAltName']
try:
 with socket.create_connection(('maps.test',8443),timeout=8) as sock:
  with ctx.wrap_socket(sock,server_hostname='attacker.invalid'):pass
 raise AssertionError('Wrong certificate hostname accepted')
except ssl.SSLError:pass
try:
 with socket.create_connection(('maps.test',8443),timeout=8) as sock:
  with ssl.create_default_context().wrap_socket(sock,server_hostname='maps.test'):pass
 raise AssertionError('Untrusted local CA accepted')
except ssl.SSLCertVerificationError:pass
code,headers,page=request('/maps-service/');assert code==200 and 'labouffe Maps' in page
assets=re.findall(r'(?:src|href)="(/maps-service/assets/[^"]+)"',page);assert len(assets)>=2;code_of_page=''
for asset in assets:
 c,h,b=request(asset);assert c==200
 assert not re.search(r'https?://(?:edge|spatial|routing|database|cache)(?=[:/])',b) and 'https://attacker.invalid' not in b
 code_of_page+=b if asset.endswith('.js') else ''
assert '/maps-service/' in code_of_page and 'api/v1/release/' in code_of_page
c,h,b=request('/maps-service/api/v1/capabilities',headers={'X-Forwarded-Host':'attacker.invalid','X-Forwarded-Proto':'http','Forwarded':'host=attacker.invalid;proto=http'})
v=json.loads(b);assert c==200 and v['release'] is None and not any(x['available'] for x in v['features'].values()) and 'attacker.invalid' not in b
for path in ['/maps-service/api/missing','/outside','/metrics','/maps-service/metrics']:
 c,h,b=request(path);assert c==404 and '<html' not in b.lower()
 assert 'maps_http_requests_total' not in b
for path in ['/maps-service/','/maps-service/api/v1/capabilities','/maps-service']:
 c,h,b=request(path,host='attacker.invalid');assert c in [404,421] and 'Location' not in h,(path,c,h)
c,h,b=request('/maps-service/healthz');assert c==200 and json.loads(b)['status']=='live'
c,h,b=request('/maps-service/readyz');assert c==503 and json.loads(b)['error']['code']=='NOT_READY'
c,h,b=request('/maps-service/api/v1/postal-codes/at-point?lon=77.59&lat=12.97');assert c==503 and json.loads(b)['error']['code']=='DATA_RELEASE_UNAVAILABLE'
c,h,b=request('/maps-service/api/v1/routes/calculate',body=b'{"locations":[{"lon":77.59,"lat":12.97},{"lon":77.60,"lat":12.98}],"profile":"car"}',headers={'Content-Type':'application/json'});assert c==503 and json.loads(b)['error']['code']=='GRAPH_UNAVAILABLE'
# Inspect redirects without allowing the HTTP library to conceal intermediate URLs.
import http.client
conn=http.client.HTTPConnection('maps.test',8080,timeout=8);conn.request('GET','/maps-service',headers={'Host':'attacker.invalid','X-Forwarded-Host':'attacker.invalid'});response=conn.getresponse();assert response.status==308 and response.getheader('Location')=='https://maps.test:8443/maps-service';conn.close()
conn=http.client.HTTPSConnection('maps.test',8443,context=ctx,timeout=8);conn.request('GET','/maps-service');response=conn.getresponse();assert response.status==308 and response.getheader('Location')=='/maps-service/';conn.close()
ports={'database':5432,'cache':6379,'edge':8780,'spatial':8781,'routing':8782};addresses=json.load(open('/proof/private-addresses.json'));blocked={}
for service,ips in addresses.items():
 for address in [service]+ips:
  try:
   s=socket.create_connection((address,ports[service]),timeout=.7);s.close();blocked[service+':'+address]=False
  except OSError:blocked[service+':'+address]=True
assert all(blocked.values()),blocked
print(json.dumps({'passed':True,'internal_metrics_publicly_denied':True,'certificate_hostname_verified':True,'wrong_sni_handshake_rejected':True,'untrusted_local_ca_rejected':True,'html_assets_https':len(assets),'prefix':'/maps-service/','redirects':'canonical HTTPS then relative slash','spoofed_hosts_rejected':True,'liveness':200,'readiness':503,'postal_unavailable':503,'routing_unavailable':503,'private_dns_and_direct_ip_blocked':blocked,'browser_rendered':False}))
'''
        mounts = ['type=bind,src='+str(run)+',dst=/proof,readonly']
        raw, _ = isolated('https-client', script, project+'_ingress', mounts)
        report['https_observations'] = json.loads(raw)
        call('database-sentinel', base+['exec', '--no-TTY', 'database', 'psql', '-U', 'maps_bootstrap', '-d', 'maps', '-v', 'ON_ERROR_STOP=1', '-c', "CREATE TABLE public.foundation_restart_sentinel(value text PRIMARY KEY); INSERT INTO public.foundation_restart_sentinel VALUES ('preserved');"])
        call('stop-private-dependencies', base+['stop', 'database', 'cache'])
        # Product readiness stays false; this does not claim a ready identity/data stack.
        down_script = '''import json,socket,ssl,urllib.request,urllib.error
ctx=ssl.create_default_context(cafile='/proof/root-public.crt')
for path,status,code in [('/healthz',200,None),('/readyz',503,'NOT_READY'),('/api/v1/postal-codes/at-point?lon=77&lat=13',503,'DATA_RELEASE_UNAVAILABLE')]:
 try:
  with urllib.request.urlopen('https://maps.test:8443/maps-service'+path,context=ctx,timeout=8) as r:s,b=r.status,r.read()
 except urllib.error.HTTPError as e:s,b=e.code,e.read()
 assert s==status
 if code:assert json.loads(b)['error']['code']==code
print(json.dumps({'passed':True,'live_process_preserved':True,'missing_release_still_fails_closed':True,'scope':'No ready identity stack exists; full P03-T008 remains pending'}))
'''
        raw, _ = isolated('during-outage', down_script, project+'_ingress', mounts)
        report['outage_observations'] = json.loads(raw)
        call('restore-private-dependencies', base+['up', '--detach', '--wait', '--wait-timeout', '60', 'database', 'cache'], timeout=90)
        raw, _ = call('database-sentinel-after', base+['exec', '--no-TTY', 'database', 'psql', '-U', 'maps_bootstrap', '-d', 'maps', '-At', '-c', 'SELECT value FROM public.foundation_restart_sentinel'])
        if raw.strip() != 'preserved':
            raise ValueError('Database data changed after restart')
        raw, _ = isolated('https-after-recovery', script, project+'_ingress', mounts)
        report['after_recovery_observations'] = json.loads(raw)
        raw, _ = isolated('sentinel-after', "from pathlib import Path;print(Path('/sentinel/value').read_text())", mounts=['type=volume,src='+sentinel+',dst=/sentinel,readonly'])
        if raw.strip() != marker:
            raise ValueError('Independent sentinel changed')
        report.update(outcome='passed_bounded_https_and_infrastructure_recovery', independent_sentinel_preserved=True, database_data_preserved=True)
    except Exception as exc:
        errors.append(type(exc).__name__+': '+str(exc)); report['outcome']='failed'
    finally:
        if started:
            call('logs', base+['logs', '--no-color', '--tail', '60'], required=False)
            _, code = call('cleanup-owned-compose', base+['down', '--volumes', '--remove-orphans'], required=False)
            if code:errors.append('Owned fixture cleanup failed')
        if volume_created:
            value, _ = call('sentinel-owner', ['docker', 'volume', 'inspect', '--format', '{{index .Labels "mapsservice.p03.run"}}', sentinel], required=False)
            if value.strip()==rid:
                _, code=call('cleanup-owned-sentinel', ['docker', 'volume', 'rm', sentinel], required=False)
                if code:errors.append('Sentinel cleanup failed')
            else:errors.append('Sentinel owner mismatch')
        report['finished_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
        paths=[Path(__file__),ROOT/'deploy/compose.json',ROOT/'deploy/Dockerfile.app',ROOT/'deploy/cache-health.sh',ROOT/'scripts/dev/prepare_stack.py',ROOT/'config/toolchain/stack-images.json',ROOT/'docs/deployment/REVERSE-PROXY.md',ROOT/'deploy/Caddyfile.production.example']
        paths+=list((ROOT/'cmd').rglob('*.go'))+list((ROOT/'internal').rglob('*.go'))
        report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in paths}
        report['artifacts_sha256']={p.name:sha(p) for p in run.iterdir() if p.is_file()}
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(evidence=str(run.relative_to(ROOT)),outcome=report['outcome'],errors=errors),indent=2))
    return bool(errors)

if __name__=='__main__':
    raise SystemExit(main())
