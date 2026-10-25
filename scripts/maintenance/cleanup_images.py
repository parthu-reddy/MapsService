#!/usr/bin/env python3
"""Audit/remove unused old MapsService build images; never prune dependencies or data."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,re,shutil,subprocess,sys,time
import cleanup
ROOT=Path(__file__).resolve().parents[2]
OWNED={'mapsservice-foundation','mapsservice-dev-db'}
TAG=re.compile(r'^(mapsservice-foundation|mapsservice-dev-db):[0-9a-f]{24}$')

def candidates(images,used,protected,now):
    newest={}
    for image in images:
        for tag in image.get('tags') or []:
            if TAG.fullmatch(tag):
                repo=tag.split(':')[0];old=newest.get(repo)
                if old is None or image['created']>old['created']:newest[repo]=image
    result=[]
    for image in images:
        tags=image.get('tags') or [];identity=image['id']
        if len(tags)!=1 or not TAG.fullmatch(tags[0]):continue
        if any(s.split('@')[0] not in OWNED for s in image.get('digests') or []):continue
        if identity in used or identity in protected or tags[0] in protected:continue
        if identity in {x['id'] for x in newest.values()}:continue
        created=dt.datetime.fromisoformat(image['created'].replace('Z','+00:00'))
        if now-created<dt.timedelta(hours=1):continue
        result.append(image)
    return result

def strings(value):
    if isinstance(value,str):yield value
    elif isinstance(value,dict):
        for v in value.values():yield from strings(v)
    elif isinstance(value,list):
        for v in value:yield from strings(v)

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--apply',action='store_true');parser.add_argument('--approved-report',type=Path);args=parser.parse_args()
    if args.apply and not args.approved_report:parser.error('--apply requires the exact --approved-report from a prior audit')
    rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/maintenance/image-cleanup-runs'/rid;out.mkdir(parents=True);d=dict(status='running',apply=args.apply,commands=[],removed=[],skipped=[],errors=[],source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),inputs_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),ROOT/'scripts/maintenance/cleanup.py',ROOT/'tests/maintenance/test_cleanup_images.py']},host_free_bytes_before=shutil.disk_usage(ROOT).free,scope='User-authorized 24 October unused old MapsService build-image cleanup only: exact hashed app/operator tags, unused by any container; keep newest/current/protected images. No global prune, force, dependencies, cache, volume or other-project deletion.')
    def call(name,argv,required=True):
        at=time.monotonic();p=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True,timeout=60);(out/(name+'.stdout')).write_text(p.stdout);(out/(name+'.stderr')).write_text(p.stderr);d['commands'].append(dict(name=name,argv=argv,exit_code=p.returncode,elapsed_seconds=time.monotonic()-at))
        if required and p.returncode:raise ValueError(name+' failed; output retained')
        return p
    def inventory(prefix):
        ids=sorted(set(call(prefix+'-image-ids',['docker','image','ls','--all','--quiet','--no-trunc']).stdout.split()))
        fmt='{"id":{{json .Id}},"tags":{{json .RepoTags}},"digests":{{json .RepoDigests}},"created":{{json .Created}},"bytes":{{json .Size}}}'
        images=[json.loads(x) for x in call(prefix+'-images',['docker','image','inspect','--format',fmt,*ids]).stdout.splitlines()] if ids else []
        cids=call(prefix+'-container-ids',['docker','ps','--all','--quiet','--no-trunc']).stdout.split();used=set()
        if cids:
            fmt='{"image_id":{{json .Image}},"image_ref":{{json .Config.Image}}}'
            for row in call(prefix+'-containers',['docker','container','inspect','--format',fmt,*cids]).stdout.splitlines():
                c=json.loads(row);used.add(c['image_id']);used.update(i['id'] for i in images if c['image_ref'] in (i.get('tags') or [])+(i.get('digests') or []))
        return images,used
    try:
        if os.environ.get('DOCKER_HOST') or os.environ.get('DOCKER_CONTEXT'):raise ValueError('Use the configured local Unix Docker context')
        endpoint=call('local-endpoint',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}']).stdout.strip()
        if not endpoint.startswith('unix://'):raise ValueError('Local Unix Docker only')
        protected=set(strings(json.loads((ROOT/'execution/CHECKPOINT.json').read_text())))
        volumes=set(call('existing-volumes',['docker','volume','ls','--quiet']).stdout.split())
        for owner in (ROOT/'.tools/dev').glob('*/owner.json'):
            record=json.loads(owner.read_text())
            if record.get('project','')+'_database' in volumes:
                for n in ['preparation.json','operator-image.json']:
                    p=owner.parent/n
                    if p.is_file():protected.update(strings(json.loads(p.read_text())))
        images,used=inventory('before');d['docker_usage_before']=call('usage-before',['docker','system','df','--format','{{json .}}']).stdout;d['candidates']=candidates(images,used,protected,dt.datetime.now(dt.timezone.utc));d['kept_image_ids']=[i['id'] for i in images if i['id'] not in {x['id'] for x in d['candidates']}]
        if args.apply:
            approved_bytes=args.approved_report.read_bytes();approved=json.loads(approved_bytes);d['approved_report']=str(args.approved_report.resolve());d['approved_report_sha256']=hashlib.sha256(approved_bytes).hexdigest()
            if approved['source_sha256']!=d['source_sha256'] or approved['apply'] or approved['status']!='passed':raise ValueError('Approved audit differs from current cleanup policy')
            if busy:=cleanup.busy_processes(ROOT):raise ValueError('Active workspace runners; no image deletion '+','.join(map(str,busy)))
            allow={x['id'] for x in approved['candidates']}
            for index,item in enumerate(d['candidates']):
                if item['id'] not in allow:continue
                fresh,used=inventory('recheck-'+str(index));eligible={x['id'] for x in candidates(fresh,used,protected,dt.datetime.now(dt.timezone.utc))}
                if item['id'] not in eligible:d['skipped'].append(dict(id=item['id'],reason='no_longer_eligible'));continue
                result=call('remove-'+str(index),['docker','image','rm',item['id']],False)
                (d['removed'] if result.returncode==0 else d['skipped']).append(dict(id=item['id'],tags=item['tags'],logical_bytes=item['bytes'],reason='removed' if result.returncode==0 else 'docker_refused_without_force'))
            after,_=inventory('after');after_ids={i['id'] for i in after}
            if not set(d['kept_image_ids'])<=after_ids:raise ValueError('Protected/noncandidate image disappeared during cleanup')
        d['docker_usage_after']=call('usage-after',['docker','system','df','--format','{{json .}}']).stdout;d['status']='passed'
    except Exception as error:d['status']='failed';d['errors'].append(type(error).__name__+': '+str(error))
    d['host_free_bytes_after']=shutil.disk_usage(ROOT).free;d['removed_logical_bytes']=sum(x['logical_bytes'] for x in d['removed']);d['measurement_note']='Image logical sizes can share layers; host free-space changes include concurrent writes and Docker VM reclamation. Do not equate logical size sum to physical reclaimed bytes.';d['artifacts_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir() if p.is_file()};(out/'report.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(dict(status=d['status'],evidence=str((out/'report.json').relative_to(ROOT)),candidates=len(d.get('candidates',[])),removed=len(d['removed']),errors=d['errors']),indent=2));return bool(d['errors'])
if __name__=='__main__':sys.exit(main())
