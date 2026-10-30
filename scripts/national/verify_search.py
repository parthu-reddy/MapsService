#!/usr/bin/env python3
"""Read-only original-source checks of a separately restored search candidate.

This native QA tool never imports, restores, changes a serving pointer or admits
country coverage. Native query observations are not a reviewed relevance corpus.
"""
from pathlib import Path
import argparse, datetime as dt, hashlib, json, math, os, re, sys, time, urllib.request

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run, install_cancellation
DIGEST=re.compile(r'^[a-f0-9]{64}$')
IDENTITY=re.compile(r'^[1-9][0-9]{0,18}$')
IMAGE='mediagis/nominatim:5.3@sha256:71ffe5c57d253a00a1f28dc7cd5397f5e352802f9ed56366d065a20f1b43eb3a'

class Refusal(ValueError):pass

def sha(path):
    with path.open('rb') as source:return hashlib.file_digest(source,'sha256').hexdigest()

def corpus_cases(doc):
    if not isinstance(doc,dict) or doc.get('schema_version')!=1 or not DIGEST.fullmatch(str(doc.get('source_sha256',''))):raise Refusal('CORPUS_IDENTITY_INVALID')
    cases=doc.get('cases');seen=set()
    if not isinstance(cases,list) or not 1<=len(cases)<=100:raise Refusal('CORPUS_LIMIT')
    for case in cases:
        identity=case.get('osm_id');kind=case.get('osm_type');query=case.get('query');key=(kind,identity)
        if kind not in ('node','way','relation') or not isinstance(identity,str) or not IDENTITY.fullmatch(identity) or int(identity)>(1<<63)-1 or key in seen:raise Refusal('CORPUS_IDENTITY_INVALID')
        if not isinstance(query,str) or not query or len(query.encode())>128 or any(ord(c)<32 or ord(c)==127 for c in query):raise Refusal('CORPUS_QUERY_INVALID')
        if kind!='node':raise Refusal('FULL_SOURCE_GEOMETRY_REQUIRED')
        for field,limit in [('lon',180),('lat',90)]:
            value=case.get(field)
            if type(value) not in (float,int) or not math.isfinite(value) or abs(value)>limit:raise Refusal('CORPUS_GEOMETRY_INVALID')
        seen.add(key)
    return cases

def matches(row,case):
    # Native centroid/relation substitution cannot satisfy an original node
    # expectation. Record that as a finding for subsequent source review.
    if type(row.get('osm_id')) is not int or row['osm_id']!=int(case['osm_id']) or row.get('osm_type')!=case['osm_type'] or row.get('name')!=case['query']:return False
    try:lon=float(row['lon']);lat=float(row['lat'])
    except (KeyError,ValueError,TypeError):return False
    return math.isfinite(lon) and math.isfinite(lat) and abs(lon-case['lon'])<=1e-7 and abs(lat-case['lat'])<=1e-7

def regular(path,limit=None):
    if not path.is_absolute() or path.resolve()!=path or not path.is_file() or path.is_symlink() or limit is not None and path.stat().st_size>limit:raise Refusal('UNSAFE_INPUT')
    return path

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--directory',required=True,type=Path,help='Existing sealed inactive native search output')
    ap.add_argument('--build-sha256',required=True)
    ap.add_argument('--corpus',required=True,type=Path)
    ap.add_argument('--corpus-sha256',required=True)
    ap.add_argument('--container',required=True,help='Exact owned separately restored candidate')
    ap.add_argument('--port',type=int,default=8833)
    a=ap.parse_args();install_cancellation();at=time.monotonic()
    out=ROOT/'evidence/P11/country-search-qa'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True)
    report={'status':'running','scope':'Original-source native point queries only; country UI, complete addresses/PINs, reviewed relevance and geographic admission remain separate','production_ready':False,'observations':[]}
    identities={}
    try:
        if not re.fullmatch(r'maps-country-search-[a-f0-9]{12}',a.container) or not 1024<=a.port<=65535 or not DIGEST.fullmatch(a.build_sha256) or not DIGEST.fullmatch(a.corpus_sha256):raise Refusal('INVALID_CONFIGURATION')
        directory=a.directory
        regular(directory/'build.json',65536);regular(a.corpus,2<<20)
        if sha(directory/'build.json')!=a.build_sha256 or sha(a.corpus)!=a.corpus_sha256:raise Refusal('INPUT_IDENTITY_CHANGED')
        build=json.loads((directory/'build.json').read_text());doc=json.loads(a.corpus.read_text());cases=corpus_cases(doc)
        if build.get('status')!='native_index_built_pending_restore_and_search_qa' or build.get('source_sha256')!=doc['source_sha256'] or build.get('production_admitted') is not False or build.get('activated') is not False:raise Refusal('BUILD_SOURCE_MISMATCH')
        for name,key in [('index.dump','snapshot_sha256'),('native-proof.json','native_proof_sha256'),('search.json','recipe_sha256')]:
            path=regular(directory/name);before=path.stat()
            if sha(path)!=build.get(key):raise Refusal('SEALED_INPUT_CHANGED')
            identities[path]=(before.st_ino,before.st_size,before.st_mtime_ns)
        endpoint=run(['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'],cwd=ROOT,timeout=5)
        if endpoint.returncode or not endpoint.stdout.strip().startswith('unix://') or os.environ.get('DOCKER_HOST') or os.environ.get('DOCKER_CONTEXT'):raise Refusal('LOCAL_DOCKER_REQUIRED')
        inspected=run(['docker','inspect',a.container],cwd=ROOT,timeout=10)
        if inspected.returncode:raise Refusal('NATIVE_UNAVAILABLE')
        native=json.loads(inspected.stdout)[0]
        ports=native['NetworkSettings']['Ports'].get('8080/tcp',[])
        if native['Config']['Labels'].get('mapsservice.country.search.owner')!=a.container or native['Config']['Image']!=IMAGE or ports!=[{'HostIp':'127.0.0.1','HostPort':str(a.port)}] or native['State']['Running'] is not True:raise Refusal('NATIVE_OWNER_OR_ENDPOINT_CHANGED')
        def marker():
            sql="SELECT json_build_object('source',r.source_sha256,'recipe',r.recipe_sha256,'system',c.system_identifier::text,'user',current_user,'readonly',current_setting('transaction_read_only'),'superuser',(SELECT rolsuper FROM pg_roles WHERE rolname=current_user)) FROM maps_country_search_release r CROSS JOIN pg_control_system() c WHERE r.singleton"
            result=run(['docker','exec','--env','PGOPTIONS=-c default_transaction_read_only=on -c statement_timeout=2000',a.container,'setpriv','--reuid=33','--regid=33','--clear-groups','psql','-h','/var/run/postgresql','-U','www-data','-d','nominatim','-At','-v','ON_ERROR_STOP=1','-c',sql],cwd=ROOT,timeout=5)
            if result.returncode:raise Refusal('NATIVE_SOURCE_PROOF_UNAVAILABLE')
            value=json.loads(result.stdout)
            if value.get('source')!=build['source_sha256'] or value.get('recipe')!=build['recipe_sha256'] or not IDENTITY.fullmatch(str(value.get('system',''))) or value.get('system')==build['database_system_id'] or value.get('user')!='www-data' or value.get('readonly')!='on' or value.get('superuser') is not False:raise Refusal('NATIVE_SOURCE_PROOF_INVALID')
            return value
        first=marker();opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        def fetch(path,params):
            if time.monotonic()-at>150:raise Refusal('QA_DEADLINE')
            from urllib.parse import urlencode
            with opener.open('http://127.0.0.1:'+str(a.port)+path+'?'+urlencode(params),timeout=5) as response:
                if response.status!=200 or not response.headers.get('Content-Type','').startswith('application/json'):raise Refusal('NATIVE_RESPONSE_INVALID')
                raw=response.read((1<<20)+1)
            if len(raw)>1<<20:raise Refusal('NATIVE_RESPONSE_LIMIT')
            value=json.loads(raw);report['observations'].append({'path':path,'params':params,'response':value});return value
        status=fetch('/status',{'format':'json'})
        if status.get('status')!=0 or status.get('software_version')!='5.3.2':raise Refusal('NATIVE_NOT_READY')
        findings=[]
        for case in cases:
            rows=fetch('/search',{'format':'jsonv2','q':case['query'],'limit':50,'countrycodes':'in','accept-language':'en','dedupe':0})
            if not isinstance(rows,list) or len(rows)>50:raise Refusal('NATIVE_RESPONSE_INVALID')
            if not any(matches(row,case) for row in rows):findings.append({'osm_type':case['osm_type'],'osm_id':case['osm_id'],'cause':'SOURCE_POINT_NOT_RETURNED_WITH_ORIGINAL_NAME_AND_GEOMETRY'})
        if marker()!=first:raise Refusal('NATIVE_SOURCE_CHANGED')
        for path,before in identities.items():
            info=path.stat()
            if (info.st_ino,info.st_size,info.st_mtime_ns)!=before or sha(path)!=build[{'index.dump':'snapshot_sha256','native-proof.json':'native_proof_sha256','search.json':'recipe_sha256'}[path.name]]:raise Refusal('SEALED_INPUT_CHANGED')
        report.update(status='passed' if not findings else 'source_findings_require_review',findings=findings,source_cases=len(cases),source_sha256=build['source_sha256'],snapshot_sha256=build['snapshot_sha256'],database_system_id=first['system'],build_sha256=a.build_sha256,corpus_sha256=a.corpus_sha256)
    except BaseException as error:report.update(status='failed',cause=str(error) if isinstance(error,Refusal) else type(error).__name__)
    report.update(elapsed_seconds=time.monotonic()-at,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),inputs_sha256={'scripts/national/verify_search.py':sha(Path(__file__))})
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'evidence':str((out/'report.json').relative_to(ROOT)),'cause':report.get('cause')}));return report['status']!='passed'

if __name__=='__main__':raise SystemExit(main())
