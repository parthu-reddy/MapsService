#!/usr/bin/env python3
"""Install/status the user-authorized local native build-completion watcher."""
from pathlib import Path
import argparse, datetime as dt, hashlib, json, os, plistlib, shutil, subprocess, sys, time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run, install_cancellation
LABEL='com.mapsservice.build-cleanup'

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('action',choices=['install','status']);args=ap.parse_args()
    runtime=ROOT/'.tools/maintenance/build-watch';runtime.mkdir(parents=True,exist_ok=True)
    domain='gui/'+str(os.getuid())
    if args.action=='status':
        result=subprocess.run(['launchctl','print',domain+'/'+LABEL],capture_output=True,text=True,timeout=10)
        state=runtime/'state.json'
        print(json.dumps({'installed':result.returncode==0,'state':json.loads(state.read_text()) if state.is_file() else None},indent=2));return result.returncode!=0
    install_cancellation();started=time.monotonic();stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out=ROOT/'evidence/maintenance/build-watch-install'/stamp;out.mkdir(parents=True)
    report={'status':'running','commands':[],'scope':'Local event-driven native watcher for successful superseded disposable binaries. Not a Codex/model recurring task, cache purge, source/graph collection or evidence deletion.'}
    def command(name,argv,required=True,env=None,timeout=120):
        t=time.monotonic();result=run(argv,cwd=ROOT,env=env,timeout=timeout,grace=15)
        (out/(name+'.stdout')).write_text(result.stdout);(out/(name+'.stderr')).write_text(result.stderr)
        report['commands'].append({'argv':argv,'exit_code':result.returncode,'elapsed_seconds':time.monotonic()-t})
        if required and result.returncode:raise ValueError('INSTALL_COMMAND_FAILED')
        return result
    try:
        destination=Path.home()/'Library/LaunchAgents'/ (LABEL+'.plist')
        binary=runtime/'maps-build-watch'
        if destination.exists():
            existing=plistlib.loads(destination.read_bytes())
            if destination.is_symlink() or existing.get('Label')!=LABEL or existing.get('ProgramArguments',[None])[0]!=str(binary):raise ValueError('FOREIGN_LAUNCH_AGENT')
        env=dict(os.environ,GOCACHE=str(ROOT/'.tools/go-cache'))
        next_binary=runtime/'maps-build-watch.next'
        command('compile',[str(ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go'),'build','-o',str(next_binary),'./cmd/maps-build-watch'],env=env)
        plist={'Label':LABEL,'ProgramArguments':[str(binary),'--root',str(ROOT),'--python',str(Path(sys.executable).resolve())],'WorkingDirectory':str(ROOT),'RunAtLoad':True,'KeepAlive':True,'ThrottleInterval':30,'ProcessType':'Background','EnvironmentVariables':{'PATH':os.pathsep.join(dict.fromkeys([str(Path(shutil.which('docker') or '/usr/local/bin/docker').parent),str(Path(sys.executable).resolve().parent),'/usr/bin','/bin','/usr/sbin','/sbin']))},'StandardOutPath':str(runtime/'launchd.stdout'),'StandardErrorPath':str(runtime/'launchd.stderr')}
        source=out/(LABEL+'.plist');source.write_bytes(plistlib.dumps(plist))
        if destination.exists():command('stop-previous',['launchctl','bootout',domain,str(destination)],False,timeout=30)
        os.replace(next_binary,binary)
        destination.parent.mkdir(exist_ok=True);destination.write_bytes(source.read_bytes());destination.chmod(0o600)
        command('bootstrap',['launchctl','bootstrap',domain,str(destination)],timeout=30)
        command('inspect',['launchctl','print',domain+'/'+LABEL],timeout=10)
        for _ in range(300):
            try:
                state=json.loads((runtime/'state.json').read_text())
                age=(dt.datetime.now(dt.timezone.utc)-dt.datetime.fromisoformat(state['heartbeat_at_utc'].replace('Z','+00:00'))).total_seconds()
                if 0<=age<5 and state['status']!='stopped':break
            except (OSError,ValueError,KeyError):pass
            time.sleep(.2)
        else:raise ValueError('WATCH_HEARTBEAT_UNAVAILABLE')
        report.update(status='passed',launch_agent=str(destination),binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),state=state)
    except BaseException as error:
        report.update(status='failed',cause=str(error) if isinstance(error,ValueError) else type(error).__name__)
    report.update(elapsed_seconds=time.monotonic()-started,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    report['inputs_sha256']={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),*ROOT.glob('internal/buildwatch/*'),*ROOT.glob('cmd/maps-build-watch/*.go'),ROOT/'scripts/maintenance/after_build.py',ROOT/'scripts/maintenance/retire_builds.py'] if p.is_file()}
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'evidence':str((out/'report.json').relative_to(ROOT)),'cause':report.get('cause')},indent=2));return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())
