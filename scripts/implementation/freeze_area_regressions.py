#!/usr/bin/env python3
"""Freeze local source for parallel-safe CI/lifecycle/packaging verification."""
from pathlib import Path
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import traceback

ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def copy_dependencies(src,dst):
    if src.is_symlink():raise ValueError('shared dependency directory symlink rejected')
    if src.is_dir():shutil.copytree(src,dst,symlinks=True)

def main():
    stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run=ROOT/'evidence/P08/frozen-regressions'/stamp;source=run/'_source';source.mkdir(parents=True)
    report=dict(status='in_progress',commands=[],errors=[],source_directory=str(source.relative_to(ROOT)),reports={},scope='Frozen source database/CI/lifecycle/packaging for P08-W01. Concurrent search source is retained at its snapshot; no current foreign-search or rendered acceptance. Area/access/database inputs must match before acceptance.')
    dependencies=['apps/web/node_modules/maplibre-gl/dist/maplibre-gl.mjs','apps/web/node_modules/ajv/package.json','tools/api-types/node_modules/openapi-typescript/package.json']
    report['shared_dependencies_sha256_before']={n:sha(ROOT/n) for n in dependencies}
    skip={'.git','.tools','.aws','.codex','.agents','.env','evidence','data','node_modules','dist','build','__pycache__','.DS_Store'}
    def ignore(folder,names):
        return [n for n in names if n in skip or n.startswith('.env.') or (Path(folder).name=='HumanResponsibility' and n=='resources') or (Path(folder).name=='config' and n=='local')]
    try:
        for p in ROOT.iterdir():
            if p.name in skip or p.is_symlink():continue
            if p.is_dir():shutil.copytree(p,source/p.name,ignore=ignore)
            else:shutil.copyfile(p,source/p.name)
        (source/'.tools').mkdir()
        for name in ['go','go-cache','go-path','topology-oracle']:
            if (ROOT/'.tools'/name).is_dir():(source/'.tools'/name).symlink_to(ROOT/'.tools'/name,target_is_directory=True)
        # npm ci removes existing dependency contents. Never share its target
        # directory with another chat: copy package bytes into this fixture.
        for rel in ['apps/web/node_modules','tools/api-types/node_modules','tests/e2e/node_modules','experiments/P02/node_modules']:
            if (ROOT/rel).is_dir():
                p=source/rel;p.parent.mkdir(parents=True,exist_ok=True);copy_dependencies(ROOT/rel,p)
        subprocess.run(['git','init','--quiet'],cwd=source,check=True,capture_output=True)
        frozen={str(p.relative_to(source)):sha(p) for p in source.rglob('*') if p.is_file() and not p.is_symlink() and '.git' not in p.parts}
        report['frozen_source_sha256']=frozen
        steps=[('database',['python3','scripts/implementation/probe_database.py']),('areas',['python3','scripts/implementation/probe_areas.py']),('ci',['python3','scripts/dev/ci.py']),('lifecycle',['python3','scripts/implementation/probe_lifecycle.py']),('hygiene',['python3','scripts/implementation/probe_repository_hygiene.py'])]
        for name,argv in steps:
            started=dt.datetime.now(dt.timezone.utc).isoformat()
            p=subprocess.run(argv,cwd=source,capture_output=True,text=True,timeout=600)
            (run/(name+'.stdout')).write_text(p.stdout);(run/(name+'.stderr')).write_text(p.stderr)
            report['commands'].append(dict(name=name,argv=argv,cwd=str(source),exit_code=p.returncode,started_at_utc=started,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
            if p.returncode:raise ValueError(name+' failed in frozen source; original output retained')
            value=json.loads(p.stdout[p.stdout.find('{'):]);rel=value['evidence'];path=source/(rel if rel.endswith('/report.json') else rel+'/report.json')
            report['reports'][name]=str(path.relative_to(ROOT))
            print(json.dumps(dict(completed=name,evidence=report['reports'][name])),flush=True)
        # Preserve compiled Go inputs outside future Go package discovery. The
        # source bytes and the actual invocation paths are both retained.
        relocated={}
        for p in source.rglob('*.go'):
            if not p.is_symlink():q=p.with_name(p.name+'.snapshot');p.rename(q);relocated[str(p.relative_to(source))]=str(q.relative_to(source))
        for rel in report['reports'].values():
            path=ROOT/rel;original=path.with_name('original-report.json');shutil.copyfile(path,original)
            d=json.loads(path.read_text())
            d['inputs_sha256']={str((source/relocated.get(n,n)).relative_to(ROOT)):h for n,h in d['inputs_sha256'].items()}
            d['source_relocation']=dict(original_report=str(original.relative_to(ROOT)),original_report_sha256=sha(original),source_directory=str(source.relative_to(ROOT)),note='Go bytes retained as .go.snapshot after all commands completed; original commands/paths and unmodified report remain available. This report remaps input paths only.')
            path.write_text(json.dumps(d,indent=2)+'\n')
        report['inputs_sha256']={str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))}
        report['current_area_database_inputs_match']=all(sha(ROOT/n)==h for n,h in frozen.items() if n.startswith(('internal/areas/','internal/access/','internal/platform/database/','config/contracts/limits.v1.json','config/contracts/metadata.v1.json')))
        if not report['current_area_database_inputs_match']:raise ValueError('area/access/database source changed during frozen verification')
        report['shared_dependencies_preserved']=all(sha(ROOT/n)==h for n,h in report['shared_dependencies_sha256_before'].items())
        if not report['shared_dependencies_preserved']:raise ValueError('shared dependency canary changed during private-copy verification')
        report['status']='passed'
    except Exception as exc:
        report['status']='failed';report['errors'].append(str(exc));(run/'failure.txt').write_text(traceback.format_exc())
    finally:
        report['finished_at_utc']=dt.datetime.now(dt.timezone.utc).isoformat()
        report['artifacts_sha256']={str(p.relative_to(run)):sha(p) for p in run.glob('*') if p.is_file() and p.name!='.DS_Store'}
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=report['errors']),indent=2),flush=True)
    return report['status']!='passed'

if __name__=='__main__':raise SystemExit(main())
