#!/usr/bin/env python3
"""Prove Git/archive/native build exclusion with owned synthetic raw inputs."""
from pathlib import Path
import datetime,hashlib,json,os,secrets,shutil,subprocess,sys,tarfile,time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run, install_cancellation
def sha(path):
    digest=hashlib.sha256()
    with path.open('rb') as source:
        for block in iter(lambda:source.read(1024*1024),b''):digest.update(block)
    return digest.hexdigest()
def discard_successful_export(path,digest):
    if path.is_symlink() or not path.is_file() or path.stat().st_nlink!=1 or sha(path)!=digest:
        raise ValueError('Refused changed hygiene export cleanup')
    size=path.stat().st_size
    path.unlink()
    return size
def main():
    install_cancellation()
    rid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run=ROOT/'evidence/P03/repository-hygiene'/rid;run.mkdir(parents=True)
    runtime=ROOT/'.tools/P03/repository-hygiene'/rid;runtime.mkdir(parents=True)
    label='mapsservice.p03.hygiene';volume='maps-hygiene-'+secrets.token_hex(6)
    container=volume+'-image';created_volume=False;created_container=False
    commands=[];errors=[];cases=[];raw=[];marker='synthetic-hygiene-'+secrets.token_hex(20)
    paths=['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md','go.mod','go.sum','apps/web/package-lock.json','tools/api-types/package-lock.json']
    preserved={p:sha(ROOT/p) for p in paths}
    inputs={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'scripts/dev/repository_guard.py',ROOT/'scripts/dev/prepare_stack.py',ROOT/'.gitignore',ROOT/'deploy/Dockerfile.app',ROOT/'config/toolchain/stack-images.json',ROOT/'config/technology/P02-candidates.json',ROOT/'go.mod',ROOT/'go.sum',*list((ROOT/'cmd').rglob('*.go')),*list((ROOT/'internal').rglob('*.go')),*[p for p in (ROOT/'apps/web/src').rglob('*') if p.is_file()],*[ROOT/'apps/web'/p for p in ['package.json','package-lock.json','vite.config.ts','tsconfig.json','index.html']]]}
    inputs['scripts/dev/lifecycle.py']=sha(ROOT/'scripts/dev/lifecycle.py')
    inputs['scripts/dev/owned_process.py']=sha(ROOT/'scripts/dev/owned_process.py')
    report=dict(run_id=rid,started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commands=commands,errors=errors,cases_passed=cases,
                scope='Current local Git candidates, isolated actual Git index/archive and actual generated application build context/image. Synthetic data only; no credential audit, source admission, national build or production acceptance.',production_ready=False)
    env=dict(os.environ,BUILDX_CONFIG=str(ROOT/'.tools/buildx'),npm_config_cache=str(ROOT/'.tools/npm-cache'))
    def call(name,argv,cwd=ROOT,required=True,timeout=90):
        with (run/(name+'.stdout')).open('w') as out,(run/(name+'.stderr')).open('w') as err:
            p=owned_run([str(x) for x in argv],cwd=cwd,env=env,stdout=out,stderr=err,timeout=timeout,grace=2)
        commands.append(dict(name=name,argv=[str(x) for x in argv],cwd=str(cwd),exit_code=p.returncode))
        if required and p.returncode:raise ValueError(name+' failed; preserved stdout/stderr')
        return (run/(name+'.stdout')).read_text(),p.returncode
    try:
        endpoint,_=call('local-engine',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
        if not endpoint.strip().startswith('unix://') or env.get('DOCKER_HOST') or env.get('DOCKER_CONTEXT'):raise ValueError('Local default Docker context required')
        client=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
        report['sentinel_client_pin']=client
        # Register attempted ownership before invoking Docker: cancellation can
        # arrive after the daemon creates a resource but before the CLI returns.
        created_volume=True
        call('create-independent-sentinel',['docker','volume','create','--label',label+'='+rid,volume])
        def sentinel(name,code):return call(name,['docker','run','--rm','--network','none','--read-only','--memory','64m','--cpus','.5','--cap-drop','ALL','--mount','type=volume,src='+volume+',dst=/sentinel',client,'python3','-c',code])[0]
        sentinel('write-independent-sentinel',"from pathlib import Path;Path('/sentinel/value').write_text('"+marker+"')")
        # Names are unique; uploads and existing data are never replaced.
        for prefix,suffix in [('data/inbox','.pbf'),('data/derived','.pmtiles')]:
            folder=ROOT/prefix/('hygiene-'+rid);folder.mkdir(parents=True,exist_ok=False)
            path=folder/('synthetic'+suffix)
            with path.open('xb') as output:output.write(marker.encode());output.truncate(10_000_001)
            raw.append(path)
        secret=ROOT/('.env.hygiene-'+rid+'.local')
        with secret.open('x') as output:output.write('SYNTHETIC_TOKEN='+marker+'\n')
        raw.append(secret)
        manifest=[dict(path=str(p.relative_to(ROOT)),size=p.stat().st_size,sha256=sha(p),synthetic=True) for p in raw]
        (run/'synthetic-input-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
        ignored,_=call('actual-git-ignores',['git','check-ignore','--',*[p.relative_to(ROOT) for p in raw]])
        if set(ignored.splitlines())!={str(p.relative_to(ROOT)) for p in raw}:raise ValueError('Actual raw fixture not ignored')
        candidates,_=call('actual-source-candidates',['git','ls-files','--cached','--others','--exclude-standard'])
        if any(str(p.relative_to(ROOT)) in candidates.splitlines() for p in raw):raise ValueError('Raw fixture is a source candidate')
        call('actual-repository-guard',[sys.executable,'scripts/dev/repository_guard.py'],timeout=180)
        cases.append('ActualRawAndSecretInputsExcludedFromGitCandidates')
        # A real separate index/archive proves normal adds exclude uploads and
        # that force-staging ignored bytes is still rejected by the real guard.
        fixture=runtime/'workspace';(fixture/'scripts/dev').mkdir(parents=True)
        shutil.copyfile(ROOT/'.gitignore',fixture/'.gitignore')
        shutil.copyfile(ROOT/'scripts/dev/repository_guard.py',fixture/'scripts/dev/repository_guard.py')
        (fixture/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
        for path in raw:
            target=fixture/path.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,target)
        call('fixture-git-init',['git','init','--quiet','--initial-branch=main'],cwd=fixture)
        call('fixture-git-add',['git','add','.'],cwd=fixture)
        staged,_=call('fixture-git-index',['git','ls-files','--cached'],cwd=fixture)
        expected={'.gitignore','manifest.json','scripts/dev/repository_guard.py'}
        if set(staged.splitlines())!=expected:raise ValueError('Unexpected fixture source index')
        call('fixture-git-commit',['git','-c','user.name=Synthetic Maps Test','-c','user.email=fixture@invalid','-c','commit.gpgsign=false','commit','--quiet','-m','Synthetic hygiene fixture'],cwd=fixture)
        archive=runtime/'source.tar';call('fixture-git-archive',['git','archive','--format=tar','--output',archive,'HEAD'],cwd=fixture)
        with tarfile.open(archive) as content:
            if {member.name for member in content if member.isfile()}!=expected:raise ValueError('Raw/secret bytes present in source archive')
        report['source_archive_sha256']=sha(archive)
        cases.append('RealGitAddAndArchiveKeepSmallChecksumManifestOnly')
        call('force-stage-ignored-fixtures',['git','add','--force','--',*[p.relative_to(ROOT) for p in raw]],cwd=fixture)
        rejected,code=call('forced-input-guard',[sys.executable,'scripts/dev/repository_guard.py'],cwd=fixture,required=False)
        finding=json.loads(rejected)
        if not code or {r['code'] for r in finding['findings']}!={'LARGE_SOURCE_ARTIFACT','PRIVATE_OR_RAW_INPUT_CANDIDATE'} or marker in rejected:raise ValueError('Force-staged inputs not safely rejected')
        cases.append('ForcedRawAndSecretStagingRejectedWithoutContentEcho')
        buildroot=runtime/'native'
        call('actual-prepare-stack',[sys.executable,'scripts/dev/prepare_stack.py','--runtime',str(buildroot.relative_to(ROOT)),'--base','/maps-service/','--port','8799'],timeout=180)
        build=buildroot/'image'
        expected_image={'Dockerfile','maps-edge','maps-spatial','maps-routing','maps-probe'}
        actual={str(p.relative_to(build)) for p in build.rglob('*') if p.is_file()}
        if actual!=expected_image:raise ValueError('Unexpected actual Docker upload context')
        report['actual_build_context']={p.name:dict(size=p.stat().st_size,sha256=sha(p)) for p in build.iterdir()}
        for path in build.iterdir():
            if marker.encode() in path.read_bytes():raise ValueError('Synthetic input leaked to Docker build upload')
        prep=json.loads((buildroot/'preparation.json').read_text());report['preparation']=prep
        image=prep['application_image'];call('image-inspect',['docker','image','inspect',image])
        created_container=True
        call('create-owned-inspection-container',['docker','create','--name',container,'--label',label+'='+rid,image])
        exported=runtime/'image.tar';call('actual-image-export',['docker','export','--output',exported,container])
        image_files=[]
        with tarfile.open(exported) as content:
            for member in content:
                if not member.isfile():continue
                image_files.append(member.name)
                runtime_files={'.dockerenv','dev/console','etc/hostname','etc/hosts','etc/resolv.conf'}
                if member.name not in expected_image-{'Dockerfile'}|runtime_files:raise ValueError('Unexpected file in actual image')
                if member.name in runtime_files and member.size!=0:raise ValueError('Unexpected data in container runtime placeholder')
                if marker.encode() in content.extractfile(member).read():raise ValueError('Synthetic input leaked into image')
        report['image_regular_files']=image_files;report['image_export_sha256']=sha(exported)
        cases.append('ActualDockerUploadAndExportContainOnlyApplicationBinaries')
        if sentinel('read-independent-sentinel',"from pathlib import Path;print(Path('/sentinel/value').read_text())").strip()!=marker:raise ValueError('Independent user-data sentinel changed')
        if preserved!={p:sha(ROOT/p) for p in paths}:raise ValueError('Original specifications or dependency locks changed')
        report['original_sources_and_locks_preserved']=True;report['independent_volume_preserved']=True
        cases.append('OriginalSpecificationsLocksAndIndependentVolumePreserved')
        report['status']='passed'
    except Exception as exc:errors.append(type(exc).__name__+': '+str(exc));report['status']='failed'
    finally:
        for kind,name,created in [('container',container,created_container),('volume',volume,created_volume)]:
            if not created:continue
            selector='.Config.Labels' if kind=='container' else '.Labels'
            actual,_=call('owner-'+kind,['docker',kind,'inspect','--format','{{index '+selector+' "'+label+'"}}',name],required=False)
            if actual.strip()==rid:
                _,code=call('remove-owned-'+kind,['docker','rm','--force',name] if kind=='container' else ['docker','volume','rm',name],required=False)
                if code:errors.append('Owned cleanup failed: '+kind)
            else:errors.append('Owner mismatch: '+kind)
        # Synthetic bytes are retained in the ignored isolated fixture. Remove
        # only the newly-created originals after verifying their exact hashes.
        for path in raw:
            row=next((x for x in locals().get('manifest',[]) if x['path']==str(path.relative_to(ROOT))),None)
            if row and path.is_file() and sha(path)==row['sha256']:
                path.unlink()
                if path.parent.name=='hygiene-'+rid:path.parent.rmdir()
            elif path.exists():errors.append('Refused changed synthetic input cleanup: '+str(path.relative_to(ROOT)))
        if errors:report['status']='failed'
        for name,digest in inputs.items():
            if sha(ROOT/name)!=digest:errors.append('Changed input: '+name);report['status']='failed'
        # Keep failed exports. Successful inspection retains the exact checksum,
        # entries and logs, then removes its reproducible temporary archive.
        if report.get('status')=='passed' and not errors:
            cleanup_at=time.monotonic()
            try:
                size=discard_successful_export(exported,report['image_export_sha256'])
                report['scratch_cleanup']=dict(operation='hygiene_export_cleanup',stage='completed',run_id=rid,
                                              cause='successful_verified_export',deleted_bytes=size,
                                              elapsed_seconds=time.monotonic()-cleanup_at,
                                              path=str(exported.relative_to(ROOT)))
            except (OSError,ValueError):
                errors.append('Verified export cleanup failed; scratch retained where available')
                report['status']='failed'
        report.update(finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),inputs_sha256=inputs,
                      artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file()})
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(evidence=str(run.relative_to(ROOT)),status=report['status'],cases_passed=cases,errors=errors),indent=2))
    return bool(errors)
if __name__=='__main__':raise SystemExit(main())
