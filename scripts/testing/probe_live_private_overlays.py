#!/usr/bin/env python3
"""Local-only HTTP assertions for P06-T027/T028; not rendered procedure closure."""
from pathlib import Path
import datetime as dt,hashlib,json,os,secrets,subprocess,sys,time,uuid
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from local_identity_client import LocalIdentityClient,ORIGIN

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    started=time.monotonic();stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    folder=ROOT/'evidence/P06/live-overlay-http'/stamp;folder.mkdir(parents=True)
    fixture_path=ROOT/'tests/fixtures/local-stack/private-overlay-procedures.json';fixture=json.loads(fixture_path.read_text())
    archive=ROOT/'.tools/local-identity/public-maps/snapshot/basemap.mbtiles'
    before={'sha256':sha(archive),'bytes':archive.stat().st_size,'mtime_ns':archive.stat().st_mtime_ns}
    report={'status':'running','scope':'Verified localhost TLS and actual owned Java/Maps HTTP; no browser rendering or original acceptance completion','steps':[],'production_ready':False,'original_passes_added':0,'raw_authentication_retained':False}
    config=json.loads((ROOT/'.tools/local-identity/private/java-adapter.json').read_text())
    assert config['public_origin']==ORIGIN and config['identity']['url']=='https://identity:8446' and config['identity']['authority']=='https://identity.local/maps'
    for name in ['database','identity','identity-database','identity-cache','edge','gateway']:
        owner=subprocess.check_output(['docker','inspect','--format','{{index .Config.Labels "com.docker.compose.project"}}','maps-local-identity-'+name+'-1'],text=True,timeout=10).strip();assert owner=='maps-local-identity'
    def sql(query):
        result=subprocess.run(['docker','exec','-i','maps-local-identity-database-1','psql','-X','-q','-v','ON_ERROR_STOP=1','-U','maps_bootstrap','-d','maps'],input=query,text=True,capture_output=True,timeout=15)
        if result.returncode:raise RuntimeError('Owned fixture operation refused')
    def check(label,pair,want=200):
        status,body=pair;report['steps'].append({'assertion':label,'status':status,'expected':want});assert status==want,label;return body
    owner,viewer=LocalIdentityClient(),LocalIdentityClient();a=b=area='';current=None;cleanup=[]
    try:
        first=secrets.randbelow(1000000);a=owner.login('9000'+str(first).zfill(6));b=viewer.login('9000'+str((first+1)%1000000).zfill(6));assert a!=b
        sql(f"INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('https://identity.local/maps','{a}','editor',true),('https://identity.local/maps','{b}','viewer',true) ON CONFLICT(issuer,subject) DO UPDATE SET active=true,approved=true,role=EXCLUDED.role,epoch=spatial.actor_authorities.epoch+1;")
        document={'name':fixture['area_name'],'geometry':fixture['geometry'],'attributes':{'canary':'owned-A-only'}}
        current=check('create through current Java identity',owner.mutation('POST','/api/v1/areas',document,**{'Idempotency-Key':str(uuid.uuid4())}));area=str(uuid.UUID(current['id']))
        for _ in range(3):
            value=check('prime owner same XYZ',owner.req('GET','/api/v1/areas/overlay/0/0/0'));report['owner_observation']={'feature_count':len(value['features']),'has_expected_owned_id':any(f['id']==area for f in value['features']),'cache_headers':owner.headers,'created_geometry_state':current.get('geometry_state'),'created_lifecycle':current.get('lifecycle')};assert [f['id'] for f in value['features']]==[area],'Owner overlay must include the authored area'
            assert owner.headers['Cache-Control']=='private, no-store' and {'cookie','authorization'}<=set(x.strip().lower() for x in (owner.headers['Vary'] or '').split(',')),'Private overlay cache isolation headers must survive all local hops'
            value=check('ungranted viewer same XYZ must contain no owner canary',viewer.req('GET','/api/v1/areas/overlay/0/0/0'));assert value['features']==[],'P06-T027 ungranted viewer leaked owner canary'
            assert viewer.headers['Cache-Control']=='private, no-store'
        for query in ['?role=ADMIN','?actor='+a,'?filter=private&role=editor']:check('query authority shortcut refused',viewer.req('GET','/api/v1/areas/overlay/0/0/0'+query),400)
        value=check('forged actor headers carry no authority',viewer.req('GET','/api/v1/areas/overlay/0/0/0',headers={'X-User-Id':a,'X-User-Roles':'ADMIN'}));assert value['features']==[]
        document['geometry']['coordinates'][0][0][0]=fixture['edited_first_longitude'];document['geometry']['coordinates'][0][-1][0]=fixture['edited_first_longitude']
        current=check('authorized current revision commit',owner.mutation('PUT','/api/v1/areas/'+area,document,**{'Idempotency-Key':str(uuid.uuid4()),'If-Match':current['etag']}));assert current['revision']==2
        saved=check('immediate canonical committed read',owner.req('GET','/api/v1/areas/'+area));assert saved['revision']==2
        value=check('immediate overlay committed read',owner.req('GET','/api/v1/areas/overlay/0/0/0'));assert value['features'][0]['properties']['revision']==2
        assert str(fixture['edited_first_longitude']) in json.dumps(value['features'][0]['geometry'])
        sql(f"INSERT INTO spatial.resource_grants(resource_id,issuer,subject,permissions) VALUES('{area}','https://identity.local/maps','{b}',ARRAY['read']);")
        value=check('current viewer grant admitted',viewer.req('GET','/api/v1/areas/overlay/0/0/0'));assert [f['id'] for f in value['features']]==[area]
        sql(f"DELETE FROM spatial.resource_grants WHERE resource_id='{area}' AND issuer='https://identity.local/maps' AND subject='{b}';")
        value=check('current viewer revocation removes geometry',viewer.req('GET','/api/v1/areas/overlay/0/0/0'));assert value['features']==[]
        after={'sha256':sha(archive),'bytes':archive.stat().st_size,'mtime_ns':archive.stat().st_mtime_ns};assert before==after;report['archive_unchanged']=True
        report['status']='passed'
    except BaseException as error:
        report['status']='failed';report['cause']=type(error).__name__
        if isinstance(error,AssertionError):report['assertion']=str(error)[:160]
    finally:
        if area and current:
            try:check('archive owned fixture',owner.mutation('POST','/api/v1/areas/'+area+'/archive',{},**{'Idempotency-Key':str(uuid.uuid4()),'If-Match':current['etag']}))
            except BaseException:cleanup.append('archive')
        for client,label in [(owner,'owner'),(viewer,'viewer')]:
            try:client.logout()
            except BaseException:cleanup.append(label+'_logout')
        if a and b:
            try:sql(f"DELETE FROM spatial.resource_grants WHERE resource_id='{area or '00000000-0000-0000-0000-000000000000'}' AND issuer='https://identity.local/maps' AND subject='{b}'; UPDATE spatial.actor_authorities SET approved=false,active=false,epoch=epoch+1 WHERE issuer='https://identity.local/maps' AND subject IN('{a}','{b}');")
            except BaseException:cleanup.append('grants')
        report['cleanup_errors']=cleanup
        if cleanup:report['status']='failed'
        report['elapsed_ms']=round((time.monotonic()-started)*1000);report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'scripts/dev/local_identity_client.py',fixture_path,ROOT/'internal/areas/overlay.go']}
        (folder/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'checks':len(report['steps']),'evidence':str(folder.relative_to(ROOT)),'cleanup_errors':cleanup}))
    return 0 if report['status']=='passed' else 1
if __name__=='__main__':sys.exit(main())
