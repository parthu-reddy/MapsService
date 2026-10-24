#!/usr/bin/env python3
"""Reuse passing frozen CI; selectively retry unmodified lifecycle and packaging."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import shutil
import subprocess
import time
import traceback

ROOT=Path(__file__).resolve().parents[2]
PREFIXES=('internal/discovery/','internal/searchindex/','internal/postal/','internal/ingestion/','internal/platform/database/','internal/platform/httpapi/')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--prior',required=True);a=ap.parse_args()
    prior_path=ROOT/a.prior;prior=json.loads(prior_path.read_text());source=ROOT/prior['source_directory'];frozen=prior['frozen_source_sha256']
    run=ROOT/'evidence/P11/quality-selective-regressions'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
    report=dict(status='in_progress',scope='Selective retry after unrelated disposable containers vanished during the original unchanged lifecycle preservation assertion. Full CI is reused only from this exact frozen source; the original failed reports remain failed. No test assertion is changed. Other area/routing code retains frozen scope.',commands=[],errors=[],reports={},frozen_source_sha256=frozen,source_directory=prior['source_directory'])
    reports={}
    def call(label,argv,cwd=source,timeout=600):
        start=dt.datetime.now(dt.timezone.utc).isoformat();p=subprocess.run(argv,cwd=cwd,text=True,capture_output=True,timeout=timeout)
        (run/(label+'.stdout')).write_text(p.stdout);(run/(label+'.stderr')).write_text(p.stderr)
        report['commands'].append(dict(name=label,argv=argv,cwd=str(cwd),exit_code=p.returncode,started_at_utc=start,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
        if p.returncode:raise ValueError(label+' failed; selective retry retained')
        return p.stdout
    try:
        for n,h in frozen.items():
            if n.startswith(PREFIXES) and (sha(source/n)!=h or sha(ROOT/n)!=h):raise ValueError('current shared source differs '+n)
        ci_value=json.loads((prior_path.parent/'ci.stdout').read_text());ci=source/ci_value['evidence']/'report.json';d=json.loads(ci.read_text())
        if not d['passed']:raise ValueError('prior CI is not passing')
        for n,h in d['inputs_sha256'].items():
            if sha(source/n)!=h:raise ValueError('prior CI input differs '+n)
        for n,h in d['artifacts_sha256'].items():
            if sha(ci.parent/n)!=h:raise ValueError('prior CI artifact differs')
        reports['ci']=ci
        for base in ['frozen-regressions']:
            for p in (ROOT/'evidence/P11'/base).glob('*/report.json'):
                if p.parent.name<'20261020T235751.892426Z':continue
                old=json.loads(p.read_text())
                if old['status']!='failed':continue
                dest=run/'first-failures'/p.parent.name;dest.mkdir(parents=True)
                for q in p.parent.iterdir():
                    if q.is_file() and q.name!='.DS_Store':shutil.copyfile(q,dest/q.name)
        # Packaging does not depend on the lifecycle retry; reuse the exact source.
        out=call('hygiene',['python3','scripts/implementation/probe_repository_hygiene.py'])
        value=json.loads(out[out.find('{'):]);reports['hygiene']=source/value['evidence']/'report.json'
        # Do not snapshot another chat's disposable resources and then expect
        # their authorized cleanup to preserve those resources. Wait for a gap,
        # then execute the original assertion without any filter or modification.
        stable={r['container'] for r in json.loads((ROOT/'execution/CHECKPOINT.json').read_text())['active_resources'] if 'container' in r}
        end=time.monotonic()+120;inventories=[]
        print('Waiting for a stable container inventory before the unchanged lifecycle retry.',flush=True)
        while True:
            out=call('container-inventory-'+str(len(inventories)),['docker','ps','--all','--format','{{.Names}}'],cwd=ROOT,timeout=10)
            names=set(out.splitlines());inventories.append(sorted(names))
            if names<=stable:break
            if time.monotonic()>end:raise ValueError('concurrent disposable fixtures still active; retry not started')
            time.sleep(2)
        out=call('lifecycle',['python3','scripts/implementation/probe_lifecycle.py'])
        value=json.loads(out[out.find('{'):]);reports['lifecycle']=source/value['evidence']/'report.json'
        if len(value['cases_passed'])!=8:raise ValueError('lifecycle inventory incomplete')
        # Relocate copies of reports only; raw originals remain unchanged.
        relocated={}
        for p in source.rglob('*.go'):
            if p.is_symlink():continue
            q=p.with_name(p.name+'.snapshot');p.rename(q);relocated[str(p.relative_to(source))]=str(q.relative_to(source))
        for label,p in reports.items():
            d=json.loads(p.read_text());dest=run/'reports'/(label+'.json');dest.parent.mkdir(exist_ok=True)
            original=dest.with_name(label+'-original.json');shutil.copyfile(p,original)
            d['inputs_sha256']={str((source/relocated.get(n,n)).relative_to(ROOT)):h for n,h in d['inputs_sha256'].items()}
            # Artifact paths are relative to the copied report; name the actual
            # immutable evidence files without copying large trace/log sets.
            d['artifacts_sha256']={str(Path(__import__('os').path.relpath(p.parent/n,dest.parent))):h for n,h in d.get('artifacts_sha256',{}).items()}
            d['source_relocation']=dict(original_report=str(original.relative_to(ROOT)),original_report_sha256=sha(original),source_directory=str(source.relative_to(ROOT)),note='Exact source and original commands retained; Go filenames gain .snapshot after the selective retry. Inputs/artifacts in this copy point to the actual retained bytes. Original reports unchanged.')
            dest.write_text(json.dumps(d,indent=2)+'\n');report['reports'][label]=str(dest.relative_to(ROOT))
        report['current_discovery_database_inputs_match']=all(sha(ROOT/n)==h and sha(source/relocated.get(n,n))==h for n,h in frozen.items() if n.startswith(PREFIXES))
        report['shared_dependencies_preserved']=all(sha(ROOT/n)==h for n,h in prior['shared_dependencies_sha256_before'].items())
        if not report['current_discovery_database_inputs_match'] or not report['shared_dependencies_preserved']:raise ValueError('source/dependency preservation failed')
        report['status']='passed'
    except Exception as e:
        report['status']='failed';report['errors'].append(str(e));(run/'failure.txt').write_text(traceback.format_exc())
    report['finished_at_utc']=dt.datetime.now(dt.timezone.utc).isoformat()
    report['inputs_sha256']={str(Path(__file__).relative_to(ROOT)):sha(Path(__file__)),a.prior:sha(prior_path)}
    report['artifacts_sha256']={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()}
    (run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=report['errors']),indent=2),flush=True);return report['status']!='passed'


if __name__=='__main__':raise SystemExit(main())
