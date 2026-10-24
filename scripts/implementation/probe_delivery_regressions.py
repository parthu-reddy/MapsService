#!/usr/bin/env python3
"""Sequential W03 affected regressions with exact database evidence."""
from pathlib import Path
import argparse, datetime, hashlib, json, subprocess, sys
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--database',type=Path,required=True);p.add_argument('--reuse',type=Path,help='Reuse independently passed exact-current native children; always rerun lifecycle/CI/hygiene');a=p.parse_args()
    run=ROOT/'evidence/P05/delivery-regressions'/datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
    db=a.database.resolve();db.relative_to(ROOT/'evidence/P03/database-runs');value=json.loads(db.read_text())
    if value.get('outcome')!='passed_database_foundation' or value.get('errors'):raise ValueError('passing database run required')
    for name,h in value['inputs_sha256'].items():
        if sha(ROOT/name)!=h:raise ValueError('database input drift '+name)
    for name,h in value['artifacts_sha256'].items():
        if sha(db.parent/name)!=h:raise ValueError('database artifact drift')
    sequence=[('permissions','probe_permissions.py'),('ingestion','probe_ingestion.py'),('postal','probe_postal_import.py'),('quality','probe_quality.py'),('osm','probe_osm_inputs.py'),('jobs','probe_jobs.py'),('lifecycle','probe_lifecycle.py'),('hygiene','probe_repository_hygiene.py')]
    report=dict(started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commands=[],reports={'database':str(db.relative_to(ROOT))},errors=[],scope='Shared delivery/job/machine migration compatibility: exact passing database evidence reused, affected data/lifecycle/packaging native regressions executed serially. No repeated rendered journeys or new source/production acceptance.')
    files=[Path(__file__),ROOT/'Makefile',*[ROOT/'scripts/implementation'/script for _,script in sequence]]
    report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in files}
    prior=None
    if a.reuse:
        prior_path=a.reuse.resolve();prior_path.relative_to(ROOT/'evidence/P05/delivery-regressions');prior=json.loads(prior_path.read_text())
        if prior.get('status') not in ['passed','failed']:raise ValueError('retained prior collector required')
        for name,h in prior['artifacts_sha256'].items():
            if sha(prior_path.parent/name)!=h:raise ValueError('prior collector artifact changed')
        for name in ['permissions','ingestion','postal','quality','osm','jobs']:
            child=ROOT/prior['reports'][name];r=json.loads(child.read_text())
            if r.get('status')!='passed' or r.get('errors'):raise ValueError('reused native suite not passed')
            for path,h in r['inputs_sha256'].items():
                if sha(ROOT/path)!=h:raise ValueError('reused data input drift '+path)
            for path,h in r['artifacts_sha256'].items():
                if sha(child.parent/path)!=h:raise ValueError('reused data artifact drift')
        (run/'previous-collector.json').write_bytes(prior_path.read_bytes())
        report.update(reuse_source=str(prior_path.relative_to(ROOT)),reused_reports={name:prior['reports'][name] for name in ['permissions','ingestion','postal','quality','osm','jobs']},scope='Baseline evidence filenames are corrected from .go to .go.snapshot after an actual Go ./... discovery failure. Individually passing exact-current database, permissions and five data suites are reused only after verifying every input/artifact hash, independently of the failed parent collector. The original failure is retained; lifecycle/current CI and packaging rerun serially. No application, data, parser, migration or engine code changed since those passing runs; no rendered or production acceptance.')
    for name,script in sequence:
        start=datetime.datetime.now(datetime.timezone.utc).isoformat();argv=[sys.executable,'scripts/implementation/'+script]
        if prior and name in report['reused_reports']:
            out=(prior_path.parent/(name+'.stdout')).read_text();err=(prior_path.parent/(name+'.stderr')).read_text();code=0
        else:
            try:r=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=900);out,err,code=r.stdout,r.stderr,r.returncode
            except subprocess.TimeoutExpired as e:out=e.stdout or '';out=out.decode() if isinstance(out,bytes) else out;err='Bounded regression deadline exceeded';code=124
        (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err)
        if prior and name in report['reused_reports']:
            observed=next(c for c in prior['commands'] if c['name']==name)
            if observed['exit_code']:raise ValueError('reused command failed')
            report['commands'].append({**observed,'reused_from':str(prior_path.relative_to(ROOT))})
        else:report['commands'].append(dict(name=name,argv=argv,exit_code=code,started_at_utc=start,finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
        try:
            summary=json.loads(out);path=ROOT/summary['evidence'];path=path if path.name=='report.json' else path/'report.json';path.resolve().relative_to(ROOT/'evidence')
            if not path.is_file():raise ValueError('missing report')
            report['reports'][name]=str(path.relative_to(ROOT))
            if name=='lifecycle':
                report['reports']['ci']=json.loads(path.read_text())['ci_evidence']
        except (ValueError,KeyError,TypeError):report['errors'].append('report selection failed '+name)
        print(json.dumps(dict(regression=name,exit_code=code,report=report['reports'].get(name))),flush=True)
        if code:report['errors'].append(name+' failed; retained separately')
        if report['errors']:break
    if any(sha(ROOT/p)!=h for p,h in report['inputs_sha256'].items()):report['errors'].append('regression input drift')
    report.update(status='failed' if report['errors'] else 'passed',finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file()})
    (run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(evidence=str((run/'report.json').relative_to(ROOT)),status=report['status'],errors=report['errors'])),flush=True)
    return bool(report['errors'])
if __name__=='__main__':raise SystemExit(main())
