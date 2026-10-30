#!/usr/bin/env python3
"""Engineering-only native search listener/stop diagnosis on a retained tiny dump."""
from pathlib import Path
import datetime as dt
import hashlib
import json
import secrets
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import install_cancellation,run
from outages import OutageController,OwnedFault


def digest(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def main():
    install_cancellation()
    stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out=ROOT/'evidence/P15/native-stop'/stamp;out.mkdir(parents=True)
    source=ROOT/'evidence/P13/search-adapter-runs/20261023T115331.300263Z/report.json'
    prior=json.loads(source.read_text());runtime=ROOT/prior['runtime_directory'];candidate=runtime/'candidate'
    expected=prior['fixtures_sha256']
    manifest=json.loads((candidate/'manifest.json').read_text())
    assert prior['status']=='passed' and 0<(candidate/'index.dump').stat().st_size<=256<<20
    for name,value in manifest['files_sha256'].items() if 'files_sha256' in manifest else []:
        assert digest(candidate/name)==value
    # The complete sealed files are authenticated by the existing adapter run.
    for name in ['source.osm','config.json','osm-config.json','manifest.json','index.dump']:
        key='candidate/'+name
        assert key in expected and digest(candidate/name)==expected[key],key
    name='maps-native-stop-'+secrets.token_hex(5);started=False;controller=None
    report=dict(status='failed',scope=__doc__,run_id=stamp,commands=[],errors=[],production_ready=False,inputs_sha256={str(source.relative_to(ROOT)):digest(source)})
    for p in [Path(__file__),ROOT/'scripts/releasecomposition/outages.py',ROOT/'scripts/searchindex/native.sh',ROOT/'scripts/discovery/native.py']:
        report['inputs_sha256'][str(p.relative_to(ROOT))]=digest(p)
    def call(stage,argv,timeout=30):
        tick=time.monotonic();result=run(argv,cwd=ROOT,timeout=timeout,grace=2)
        (out/(stage+'.stdout')).write_text(result.stdout);(out/(stage+'.stderr')).write_text(result.stderr)
        report['commands'].append(dict(stage=stage,argv=argv,exit_code=result.returncode,elapsed_seconds=time.monotonic()-tick))
        if result.returncode:raise RuntimeError('owned_command_failed:'+stage)
        return result.stdout
    try:
        before=call('before',['docker','ps','--all','--quiet','--no-trunc']).splitlines()
        recipe=(ROOT/'scripts/searchindex/native.sh').read_text().replace('exec runuser -u nominatim -- nominatim serve --server 127.0.0.1:8080 --threads 1','runuser -u nominatim -- python3 /native.py &\napi_pid=$!\nwait "$api_pid" || true\nexec sleep infinity')
        script=out/'native.sh';script.write_text(recipe)
        argv=['docker','run','--detach','--name',name,'--label','mapsservice.release.composition.run='+stamp,'--platform','linux/arm64','--pull','never','--network','none','--memory','2g','--memory-swap','2g','--cpus','1','--pids-limit','256','--shm-size','128m','--security-opt','no-new-privileges','--env','MAPS_SEARCH_FIXTURE=owned-disposable','--env','MAPS_DISCOVERY_FIXTURE=owned-disposable']
        for p,target in [(candidate,'/candidate'),(script,'/native.sh'),(ROOT/'scripts/discovery/native.py','/native.py')]:argv+=['--mount','type=bind,src='+str(p)+',dst='+target+',readonly']
        started=True;call('start',argv+['--entrypoint','/bin/bash',prior['engine_image'],'/native.sh','restore'])
        check="import urllib.request,time\no=urllib.request.build_opener(urllib.request.ProxyHandler({}))\nfor _ in range(100):\n try:\n  r=o.open('http://127.0.0.1:8080/status?format=json',timeout=1);assert r.status==200;break\n except OSError:time.sleep(.2)\nelse:raise RuntimeError('native_status_deadline')"
        call('native-ready',['docker','exec',name,'python3','-c',check],45)
        controller=OutageController(out/'control',name,name,stamp);controller.start()
        report['native_members']=controller.pid
        controller.state('search');controller.state('healthy')
        call('native-recovered',['docker','exec',name,'python3','-c',check],10)
        report['status']='passed'
    except Exception as error:
        report['errors'].append(error.cause if isinstance(error,OwnedFault) else type(error).__name__)
        if isinstance(error,OwnedFault):report['safe_native_diagnostic']=error.details
    finally:
        if controller:
            try:report['controller']=controller.close()
            except Exception:report['errors'].append('controller_recovery_failed')
        if started:
            owner=call('owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.release.composition.run"}}',name]).strip()
            if owner==stamp:call('cleanup',['docker','rm','--force',name])
            else:report['errors'].append('owner_mismatch')
        after=call('after',['docker','ps','--all','--quiet','--no-trunc']).splitlines();report['preexisting_preserved']=set(before)<=set(after)
        if report['errors'] or not report['preexisting_preserved']:report['status']='failed'
        report['artifacts_sha256']={str(p.relative_to(out)):digest(p) for p in out.rglob('*') if p.is_file()}
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(dict(status=report['status'],report=str((out/'report.json').relative_to(ROOT)),errors=report['errors'],safe_native_diagnostic=report.get('safe_native_diagnostic'))),flush=True)
    return report['status']!='passed'

if __name__=='__main__':raise SystemExit(main())
