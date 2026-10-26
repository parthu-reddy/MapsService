#!/usr/bin/env python3
"""Verify sealed actual-region outputs and fresh native search-dump restore."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,secrets,shutil,subprocess,time
ROOT=Path(__file__).resolve().parents[2]
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--report',type=Path,required=True);args=ap.parse_args()
    prior=args.report.resolve();d=json.loads(prior.read_text());stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out=ROOT/'evidence/P04/actual-region-verification'/stamp;work=ROOT/'.tools/P04/actual-region-verification'/stamp;out.mkdir(parents=True);work.mkdir(parents=True)
    label='mapsservice.actual-region-verification.run';name='maps-actual-restore-'+secrets.token_hex(6);volume=name+'-db';created=False;volume_created=False
    r=dict(status='failed',commands=[],errors=[],source_report=str(prior.relative_to(ROOT)),source_report_sha256=sha(prior),production_admitted=False,scope='Independent actual pilot tile decoding and fresh-cluster sealed search-dump restore; no national/source/India/production acceptance.')
    files=[Path(__file__),ROOT/'experiments/P02/verify-real-region.mjs',ROOT/'experiments/P02/package-lock.json',ROOT/'scripts/searchindex/native.sh',ROOT/'scripts/technology/real_region_native.py',ROOT/'config/searchindex/candidate-v1.json']
    r['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in files}
    def call(stage,argv,timeout=45,required=True):
        log=stage+'-'+str(len(r['commands']));at=time.monotonic();p=subprocess.run([str(x) for x in argv],cwd=ROOT,capture_output=True,timeout=timeout)
        (out/(log+'.stdout')).write_bytes(p.stdout);(out/(log+'.stderr')).write_bytes(p.stderr);r['commands'].append(dict(operation='actual_region_verification',stage=stage,log=log,argv=[str(x) for x in argv],exit_code=p.returncode,elapsed_seconds=time.monotonic()-at))
        if p.returncode and required:raise ValueError(stage+'_failed')
        return p.stdout.decode(errors='replace')
    at=time.monotonic()
    try:
        if d['status']!='passed' or d['source']['sha256']!=sha(ROOT/d['source']['path']):raise ValueError('source_report_gate')
        dump=ROOT/d['search']['snapshot']['path']
        if sha(dump)!=d['search']['snapshot']['sha256']:raise ValueError('dump_drift')
        for n,h in d['runtime_artifacts_sha256'].items():
            if sha(ROOT/n)!=h:raise ValueError('runtime_artifact_drift')
        call('decode-all-tiles',['node',ROOT/'experiments/P02/verify-real-region.mjs',prior,prior.parent/'oracle.json',out/'tiles.json'])
        candidate=work/'candidate';candidate.mkdir();shutil.copyfile(ROOT/d['source']['path'],candidate/'source.osm.pbf');shutil.copyfile(dump,candidate/'index.dump')
        native=out/'native-search.sh';native.write_text((ROOT/'scripts/searchindex/native.sh').read_text().replace('/candidate/source.osm','/candidate/source.osm.pbf'))
        image=json.loads((ROOT/'config/searchindex/candidate-v1.json').read_text())['engine_image']
        call('create-volume',['docker','volume','create','--label',label+'='+stamp,volume]);volume_created=True
        argv=['docker','run','--detach','--name',name,'--label',label+'='+stamp,'--platform','linux/arm64','--pull','never','--network','none','--memory','2g','--memory-swap','2g','--cpus','1','--pids-limit','256','--security-opt','no-new-privileges:true','--tmpfs','/tmp:rw,size=128m','--env','MAPS_SEARCH_FIXTURE=owned-disposable','--mount','type=volume,src='+volume+',dst=/var/lib/postgresql']
        for src,dst in [(candidate,'/candidate'),(native,'/native.sh'),(ROOT/'scripts/technology/real_region_native.py','/check.py'),(prior.parent/'oracle.json','/oracle.json')]:argv+=['--mount','type=bind,src='+str(src.resolve())+',dst='+dst+',readonly']
        call('restore-start',argv+['--entrypoint','/bin/bash',image,'/native.sh','restore']);created=True
        ready_at=time.monotonic()
        while time.monotonic()-ready_at<180:
            state=json.loads(call('state',['docker','inspect','--format','{{json .State}}',name]))
            if not state['Running']:raise ValueError('restore_native_failed')
            value=call('readiness',['docker','exec',name,'python3','-c',"import urllib.request;print(urllib.request.urlopen('http://127.0.0.1:8080/status?format=json',timeout=1).status)"],required=False)
            if value.strip()=='200':break
            if shutil.disk_usage(ROOT).free<8<<30:raise ValueError('free_space_gate')
            time.sleep(1)
        else:raise ValueError('restore_deadline')
        proof=json.loads(call('native-source-canaries',['docker','exec',name,'python3','/check.py','search'],timeout=90))
        if proof!=d['search']|{}:
            # Snapshot metadata is host-owned and not part of native canaries.
            if proof!={k:v for k,v in d['search'].items() if k!='snapshot'}:raise ValueError('restored_source_canary_mismatch')
        system=call('new-cluster-id',['docker','exec',name,'runuser','-u','postgres','--','psql','-At','-c','SELECT system_identifier FROM pg_control_system()']).strip()
        peak=int(call('memory',['docker','exec',name,'cat','/sys/fs/cgroup/memory.peak']).strip())
        r.update(status='passed',restored=proof,database_system_id=system,worker_peak_bytes=peak,restore_elapsed_seconds=time.monotonic()-ready_at,image=image,tiles=json.loads((out/'tiles.json').read_text()))
        if sha(dump)!=d['search']['snapshot']['sha256']:raise ValueError('retained_dump_mutated')
    except Exception as error:r['status']='failed';r['errors'].append(str(error) if isinstance(error,ValueError) else type(error).__name__)
    finally:
        if created:
            owner=call('container-owner',['docker','inspect','--format','{{index .Config.Labels "'+label+'"}}',name],required=False).strip()
            if owner==stamp:call('native-logs',['docker','logs',name],required=False);call('cleanup-container',['docker','rm','--force',name],required=False)
        if volume_created:
            owner=call('volume-owner',['docker','volume','inspect','--format','{{index .Labels "'+label+'"}}',volume],required=False).strip()
            if owner==stamp:call('cleanup-volume',['docker','volume','rm',volume],required=False)
        r['elapsed_seconds']=time.monotonic()-at;r['artifacts_sha256']={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file()};(out/'report.json').write_text(json.dumps(r,indent=2)+'\n')
    print(json.dumps(dict(status=r['status'],report=str((out/'report.json').relative_to(ROOT)),errors=r['errors'])),flush=True)
    return r['status']!='passed'
if __name__=='__main__':raise SystemExit(main())
