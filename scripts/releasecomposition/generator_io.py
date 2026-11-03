"""Owned Linux load-generator storage; verify exports before retiring scratch."""
from pathlib import Path
import hashlib,json,os,secrets,shutil,subprocess,threading,time
from owned_process import run
from fixture_diagnostics import stage_event

IMAGE='mediagis/nominatim:5.3@sha256:71ffe5c57d253a00a1f28dc7cd5397f5e352802f9ed56366d065a20f1b43eb3a'
STAGES={'readiness','baseline','healthy','exhausted','recovery'}

def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def verified_append(source,target,expected):
    source,target=Path(source),Path(target)
    if source.is_symlink() or not source.is_file() or source.stat().st_nlink!=1 or source.stat().st_size>512<<20 or sha(source)!=expected:raise ValueError('generator_export_integrity_failed')
    if target.exists() and (target.is_symlink() or not target.is_file() or target.stat().st_nlink!=1):raise ValueError('generator_export_target_invalid')
    offset=target.stat().st_size if target.exists() else 0
    size=source.stat().st_size
    with source.open('rb')as inp,target.open('ab')as output:shutil.copyfileobj(inp,output,1<<20)
    if target.stat().st_size!=offset+size:raise ValueError('generator_export_length_failed')
    source.unlink()
    return dict(offset=offset,bytes=size,sha256=expected)

class LinuxGeneratorIO:
    def __init__(self,root,out,label,stamp,env,call):
        self.root,self.out,self.label,self.stamp,self.env,self.call=Path(root),Path(out),label,stamp,env,call
        self.volume='maps-build-isolation-generator-'+secrets.token_hex(5)
        self.unexported=False;self.exports=[];self.stop=threading.Event();self.thread=None;self.created=False;self.seed_hashes={}

    def prepare(self):
        label,stamp=self.label,self.stamp
        self.call('generator-volume',['docker','volume','create','--label',label+'='+stamp,self.volume]);self.created=True
        expected={
          '/data/node':sha(self.root/'.tools/node-linux-v24.16.0/node'),
          '/data/runner/mixed-public-load.mjs':sha(self.root/'scripts/performance/mixed-public-load.mjs'),
          '/data/runner/open-arrival.mjs':sha(self.root/'scripts/performance/open-arrival.mjs')}
        uid,gid=os.getuid(),os.getgid()
        command='mkdir -p /data/runner /data/results && cp /source-node /data/node && cp /source-runner/mixed-public-load.mjs /source-runner/open-arrival.mjs /data/runner/ && chmod 0555 /data/node /data/runner /data/runner/*.mjs && chmod 0770 /data/results && chown '+str(uid)+':'+str(gid)+' /data/results && sha256sum /data/node /data/runner/mixed-public-load.mjs /data/runner/open-arrival.mjs'
        argv=self.helper('/bin/sh',['-c',command],readonly=False)
        at=argv.index('--entrypoint');argv[at:at]=['--cap-add','CHOWN','--mount','type=bind,src='+str(self.root/'.tools/node-linux-v24.16.0/node')+',dst=/source-node,readonly','--mount','type=bind,src='+str(self.root/'scripts/performance')+',dst=/source-runner,readonly']
        observed=self.parse_hashes(self.call('generator-volume-seed',argv,timeout=45))
        if observed!=expected:raise ValueError('generator_seed_hash_mismatch')
        self.seed_hashes=observed

    def helper(self,entry,args,readonly=True):
        return ['docker','run','--rm','--label',self.label+'='+self.stamp,'--platform','linux/arm64','--pull','never','--network','none','--read-only',*(['--user',str(os.getuid())+':'+str(os.getgid())]if readonly else []),'--memory','256m','--memory-swap','256m','--cpus','1','--pids-limit','64','--cap-drop','ALL','--security-opt','no-new-privileges:true','--mount','type=volume,src='+self.volume+',dst=/data'+(',readonly'if readonly else ''),'--entrypoint',entry,IMAGE,*args]

    @staticmethod
    def parse_hashes(raw):
        result={}
        for line in raw.splitlines():
            parts=line.split()
            if len(parts)!=2 or len(parts[0])!=64 or any(c not in '0123456789abcdef'for c in parts[0]) or parts[1]in result:raise ValueError('generator_hash_inventory_invalid')
            result[parts[1]]=parts[0]
        return result

    def command(self,stage,config,serving):
        if stage not in STAGES or not serving.startswith('maps-release-composition-'):raise ValueError('generator_scope_invalid')
        self.unexported=True
        name='maps-build-isolation-load-'+secrets.token_hex(5)
        argv=['docker','run','--name',name,'--label',self.label+'='+self.stamp,'--platform','linux/arm64','--pull','never','--network','container:'+serving,'--read-only','--user',str(os.getuid())+':'+str(os.getgid()),'--memory','256m','--memory-swap','256m','--cpus','1','--cpuset-cpus','6','--pids-limit','64','--cap-drop','ALL','--security-opt','no-new-privileges:true','--tmpfs','/tmp:rw,size=8m','--mount','type=volume,src='+self.volume+',dst=/data','--mount','type=bind,src='+str(config)+',dst=/config.json,readonly','--entrypoint','/data/node',IMAGE,'/data/runner/mixed-public-load.mjs','/config.json','/data/results/'+stage+'-load-result.json','/data/results/'+stage+'-responses.jsonl','/data/results/progress.json']
        (self.out/'generator-current.json').write_text(json.dumps(dict(stage=stage,container=name,volume=self.volume,outputs='owned_linux_volume'))+'\n')
        return name,argv

    def start_monitor(self,name):
        self.stop.clear()
        def monitor():
            while not self.stop.wait(30):
                started=time.monotonic()
                try:
                    result=subprocess.run(['docker','exec',name,'/bin/cat','/data/results/progress.json'],capture_output=True,text=True,timeout=3)
                    if result.returncode==0 and len(result.stdout)<4096:
                        row=json.loads(result.stdout)
                        if row.get('run_id')==self.stamp:(self.out/'progress.json').write_text(json.dumps(row)+'\n')
                    elif result.returncode:
                        stage_event(self.out,self.stamp,'generator_progress','completed',operation='build_serving_isolation',elapsed_seconds=time.monotonic()-started,error_kind='optional_progress_unavailable')
                except (OSError,ValueError,subprocess.TimeoutExpired):
                    stage_event(self.out,self.stamp,'generator_progress','completed',operation='build_serving_isolation',elapsed_seconds=time.monotonic()-started,error_kind='optional_progress_unavailable')
        self.thread=threading.Thread(target=monitor,daemon=True);self.thread.start()

    def stop_monitor(self):
        self.stop.set()
        if self.thread:
            self.thread.join(timeout=4)
            if self.thread.is_alive():raise ValueError('generator_monitor_did_not_stop')

    def export(self,stage):
        started=time.monotonic()
        stage_event(self.out,self.stamp,stage+'-rows-export','started',operation='build_serving_isolation')
        try:receipt=self._export(stage)
        except Exception:
            stage_event(self.out,self.stamp,stage+'-rows-export','completed',operation='build_serving_isolation',elapsed_seconds=time.monotonic()-started,error_kind='generator_export_unverified')
            raise
        stage_event(self.out,self.stamp,stage+'-rows-export','completed',operation='build_serving_isolation',elapsed_seconds=time.monotonic()-started,error_kind='none')
        return receipt

    def _export(self,stage):
        if stage not in STAGES:raise ValueError('generator_scope_invalid')
        summary='/data/results/'+stage+'-load-result.json';rows='/data/results/'+stage+'-responses.jsonl'
        hashes=self.parse_hashes(self.call(stage+'-generator-hashes',self.helper('/usr/bin/sha256sum',[summary,rows,'/data/node'])))
        if set(hashes)!={summary,rows,'/data/node'}or hashes['/data/node']!=self.seed_hashes['/data/node']:raise ValueError('generator_export_hash_inventory_failed')
        raw=self.call(stage+'-generator-summary',self.helper('/bin/cat',[summary]))
        if hashlib.sha256(raw.encode()).hexdigest()!=hashes[summary]:raise ValueError('generator_summary_export_integrity_failed')
        (self.out/(stage+'-load-result.json')).write_text(raw)
        temporary=self.out/(stage+'-responses.export');stderr=self.out/(stage+'-rows-export.stderr')
        started=time.monotonic();argv=self.helper('/bin/cat',[rows])
        with temporary.open('wb')as stream,stderr.open('wb')as error:
            result=run(argv,cwd=self.root,env=self.env,timeout=90,grace=3,stdout=stream,stderr=error)
        if result.returncode:raise ValueError('generator_rows_export_failed')
        receipt=verified_append(temporary,self.out/'responses.jsonl',hashes[rows]);receipt.update(stage=stage,summary_sha256=hashes[summary],elapsed_seconds=time.monotonic()-started)
        self.exports.append(receipt);self.unexported=False
        return receipt

    def close(self):
        self.stop_monitor()
        if not self.created:return dict(status='not_created',volume=self.volume,exports=self.exports,seed_hashes=self.seed_hashes)
        if self.unexported:return dict(status='preserved_unexported',volume=self.volume,exports=self.exports,seed_hashes=self.seed_hashes)
        owner=self.call('generator-volume-owner',['docker','volume','inspect','--format','{{index .Labels "'+self.label+'"}}',self.volume]).strip()
        if owner!=self.stamp:raise ValueError('generator_volume_owner_mismatch')
        self.call('generator-volume-cleanup',['docker','volume','rm',self.volume])
        return dict(status='verified_exported_removed',volume=self.volume,exports=self.exports,seed_hashes=self.seed_hashes)
