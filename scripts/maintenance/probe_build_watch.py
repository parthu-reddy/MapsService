#!/usr/bin/env python3
"""Real macOS filesystem event -> guarded retirement on an isolated owned fixture."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,shutil,signal,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import install_cancellation

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--binary',required=True,type=Path);args=ap.parse_args();install_cancellation()
    rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/maintenance/build-watch-native'/rid;out.mkdir(parents=True)
    fixture=ROOT/'.tools/maintenance/build-watch-probe'/rid;fixture.mkdir(parents=True)
    report={'status':'running','scope':'Actual native event delivery and real guarded unlink of tiny isolated executables; no product/source acceptance','checks':[]};child=None;started=time.monotonic()
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    def wait(check):
        end=time.monotonic()+50
        while time.monotonic()<end:
            if child.poll() is not None:raise ValueError('WATCH_EXITED')
            try:
                value=check()
                if value:return value
            except (OSError,ValueError,KeyError):pass
            time.sleep(.2)
        raise ValueError('NATIVE_EVENT_DEADLINE')
    def generation(stamp, status):
        binary=fixture/'.tools/P03/build-watch-fixture'/stamp/'maps-probe';binary.parent.mkdir(parents=True,exist_ok=True);binary.write_bytes(('generated '+stamp).encode());binary.chmod(0o755)
        receipt=fixture/'evidence/P03/build-watch-fixture'/stamp/'report.json';receipt.parent.mkdir(parents=True,exist_ok=True)
        data={'status':status,'errors':[],'finished_at_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'build_sha256':{str(binary.relative_to(fixture)):sha(binary)}}
        receipt.write_text(json.dumps(data));return binary,receipt,data
    try:
        for name in ['scripts/maintenance/after_build.py','scripts/maintenance/retire_builds.py','scripts/maintenance/cleanup.py','scripts/maintenance/reclaim_builds.py','scripts/dev/owned_process.py']:
            target=fixture/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,target)
        (fixture/'execution').mkdir();(fixture/'execution/STATE.json').write_text(json.dumps({'work_packages':{},'scenarios':{}}));(fixture/'execution/CHECKPOINT.json').write_text(json.dumps({'active_resources':[]}))
        sentinel=fixture/'evidence/original-failure.log';sentinel.parent.mkdir(exist_ok=True);sentinel.write_bytes(b'original failure evidence preserved')
        old,old_receipt,_=generation('20261029T000001.000000Z','passed')
        failed,failed_receipt,_=generation('20261029T000002.000000Z','failed')
        retained={str(p.relative_to(fixture)):sha(p) for p in [old_receipt,failed_receipt,sentinel]}
        argv=[str(args.binary.resolve()),'--root',str(fixture.resolve()),'--python',str(Path(sys.executable).resolve())];report['argv']=argv
        stdout=(out/'watch.stdout').open('w');stderr=(out/'watch.stderr').open('w')
        child=subprocess.Popen(argv,cwd=ROOT,stdout=stdout,stderr=stderr,start_new_session=True)
        statepath=fixture/'.tools/maintenance/build-watch/state.json'
        def idle():
            state=json.loads(statepath.read_text());return state if state['status']=='idle' and state['last_cleanup'].get('status')=='not_needed' else None
        first=wait(idle);assert old.is_file() and failed.is_file();report['checks'].append('failed replacement preserves last successful executable')
        newer,receipt,data=generation('20261029T000003.000000Z','failed')
        prior=first['last_cleanup']['evidence']
        second=wait(lambda:(s if (s:=idle()) and s['last_cleanup']['evidence']!=prior else None))
        assert old.is_file();report['checks'].append('new failed completion event preserves last success')
        data['status']='passed';receipt.write_text(json.dumps(data))
        wait(lambda:not old.exists());assert newer.is_file() and failed.is_file()
        wait(lambda:json.loads(statepath.read_text())['status']=='idle')
        report['checks'].append('successful receipt filesystem event retires recent old binary and preserves latest plus failed binary')
        for n,h in retained.items():assert sha(fixture/n)==h,n
        report['checks'].append('original evidence and failed receipts retain exact bytes')
        shutil.copytree(fixture/'evidence/maintenance',out/'child-receipts')
        os.killpg(child.pid,signal.SIGTERM);child.wait(timeout=20)
        assert child.returncode==0
        assert json.loads(statepath.read_text())['status']=='stopped'
        report['checks'].append('normal cancellation stops native observer and records stopped state')
        report['status']='passed';report['binary_sha256']=sha(args.binary);stdout.close();stderr.close()
        shutil.rmtree(fixture)
    except BaseException as error:
        report.update(status='failed',cause=str(error) if isinstance(error,ValueError) else type(error).__name__,retained_fixture=str(fixture.relative_to(ROOT)))
    finally:
        if child and child.poll() is None:
            os.killpg(child.pid,signal.SIGTERM)
            try:child.wait(timeout=20)
            except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=5)
        report.update(elapsed_seconds=time.monotonic()-started,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
        report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),*ROOT.glob('internal/buildwatch/*'),*ROOT.glob('cmd/maps-build-watch/*.go'),ROOT/'scripts/maintenance/after_build.py',ROOT/'scripts/maintenance/retire_builds.py',ROOT/'scripts/maintenance/cleanup.py',ROOT/'scripts/maintenance/reclaim_builds.py',ROOT/'scripts/dev/owned_process.py'] if p.is_file()}
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'evidence':str((out/'report.json').relative_to(ROOT)),'checks':len(report['checks']),'cause':report.get('cause')},indent=2));return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())
