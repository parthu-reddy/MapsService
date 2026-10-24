#!/usr/bin/env python3
"""Bounded MapsService cleanup. Dry-run by default; retain a receipt for every run."""
from pathlib import Path
import argparse
import datetime as dt
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
CACHES = {'.tools/go-cache', '.tools/npm-cache', '.tools/pip-cache'}
SCHEMA = re.compile(r'^\.tools/P(?:09|10|11|12|13)/[A-Za-z0-9_-]+/\d{8}T\d{6}\.\d{6}Z/schema/node_modules$')


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def allowed(root, rel, refs):
    """Allow only disposable caches/installations; reject traversal and symlinks."""
    if rel not in CACHES and not SCHEMA.fullmatch(rel):
        return False
    p = root / rel
    if any(x.is_symlink() for x in [p, *p.parents] if x != root.parent):
        return False
    if not p.is_dir() or root.resolve() not in p.resolve().parents:
        return False
    if any(n == rel or n.startswith(rel + '/') for n in refs):
        return False
    if rel not in CACHES and not all((p.parent / n).is_file() for n in ['package.json', 'package-lock.json']):
        return False
    return True


def references(root):
    refs = set()
    state = json.loads((root / 'execution/STATE.json').read_text())
    for group in ['work_packages', 'scenarios']:
        for row in state[group].values():
            if not row.get('evidence_path'):
                continue
            d = json.loads((root / row['evidence_path']).read_text())
            refs.update(d.get('inputs_sha256', {}))
            refs.update(x['path'] for x in d.get('artifacts', []))
    return refs


def busy_processes(root):
    # If inspection is unavailable, fail closed rather than guessing idle.
    raw = subprocess.check_output(['ps', '-axo', 'pid=,comm=,args='], text=True)
    own = {os.getpid(), os.getppid()}
    busy = []
    for line in raw.splitlines():
        fields = line.strip().split(None, 2)
        if len(fields) < 3 or int(fields[0]) in own:
            continue
        pid, comm, args = fields
        relevant = bool(re.search(r'(?:^|/)(?:go|node|npm|python[\d.]*)\b', comm, re.I))
        cwd = ''
        if relevant and str(root) not in args:
            probe = subprocess.run(['lsof','-a','-p',pid,'-d','cwd','-Fn'],text=True,capture_output=True,timeout=10)
            cwd = '\n'.join(v[1:] for v in probe.stdout.splitlines() if v.startswith('n'))
            if probe.returncode and not cwd:
                # A process may disappear while inspected; a still-live unknown
                # process is not evidence of an idle workspace.
                try:
                    os.kill(int(pid),0)
                except ProcessLookupError:
                    continue
                raise RuntimeError('Cannot determine runner working directory: '+pid)
        if (relevant and (str(root) in args or str(root) in cwd)) or re.search(r'(?:^|/)go (?:build|test|run|install)\b', args):
            busy.append(int(pid))
    return busy


def disposable(labels, name, protected):
    return (name.startswith('maps-') and name not in protected and
            any(k.startswith('mapsservice.') and (k.endswith('.run') or k == 'mapsservice.p03.hygiene') and v for k, v in labels.items()))


def inspect_resource(kind, identity, call):
    # Retain only cleanup metadata. Full inspect output can contain environment
    # credentials or volume driver secrets belonging to another application.
    fields = ['.Name', '.Created', '.Config.Labels', '.State.Status'] if kind == 'container' else ['.Name', '.Created' if kind == 'network' else '.CreatedAt', '.Labels', '.Containers' if kind == 'network' else '.Name']
    fmt = '\n'.join('{{json '+f+'}}' for f in fields)
    values = [json.loads(line) for line in call(['docker',kind,'inspect','--format',fmt,identity]).splitlines()]
    name,created,labels,last = values
    if kind == 'container':
        return dict(Name=name,Created=created,Config=dict(Labels=labels),State=dict(Status=last))
    return dict(Name=name,Created=created,Labels=labels,Containers=last if kind=='network' else {})


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--approved-report', type=Path, help='Restrict filesystem cleanup to a reviewed exact path list')
    ap.add_argument('--docker', action='store_true', help='Include unreferenced old MapsService disposable Docker resources')
    ap.add_argument('--min-age-hours', type=float, default=24)
    a = ap.parse_args()
    if a.min_age_hours < 24:
        ap.error('Docker resource retention is at least 24 hours')
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = ROOT / 'evidence/maintenance/cleanup-runs' / stamp
    out.mkdir(parents=True)
    report = dict(status='running',apply=a.apply,commands=[],filesystem=[],docker=[],errors=[],skipped=[],scope='Only allowlisted disposable caches/dependencies and old unused MapsService-labelled Docker fixtures; preserve evidence/data/releases/pinned images and other projects.')
    before = shutil.disk_usage(ROOT).free

    def call(argv):
        p = subprocess.run(argv, text=True, capture_output=True, timeout=60)
        report['commands'].append(dict(argv=argv,exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr))
        if p.returncode:
            raise RuntimeError('Command failed: ' + ' '.join(argv[:3]))
        return p.stdout

    lock = None
    try:
        lock = (ROOT / '.tools/maintenance-cleanup.lock').open('a')
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        busy = busy_processes(ROOT)
        if busy:
            raise RuntimeError('MapsService build/runner activity or concurrent Go compiler; retry when idle. PIDs=' + str(busy))
        refs = references(ROOT)
        if a.approved_report:
            source = json.loads(a.approved_report.read_text())
            if source['root'] != str(ROOT):
                raise ValueError('Proposal belongs to another workspace')
            candidates = [x['relative_path'] for x in source['items']]
            report['approved_report'] = str(a.approved_report.resolve())
            report['approved_report_sha256'] = sha(a.approved_report)
        else:
            candidates = sorted(CACHES | {str(p.relative_to(ROOT)) for phase in ['P09','P10','P11','P12','P13'] for p in (ROOT/'.tools'/phase).glob('*/*/schema/node_modules')})
        # Inspect all Docker mounts before any filesystem mutation.
        endpoint = call(['docker','context','inspect','--format','{{.Endpoints.docker.Host}}']).strip()
        if not endpoint.startswith('unix://') or os.environ.get('DOCKER_HOST') or os.environ.get('DOCKER_CONTEXT'):
            raise ValueError('Require default local Unix Docker context')
        containers = call(['docker','ps','-aq']).split()
        mounts = []
        for cid in containers:
            mounts.extend(json.loads(call(['docker','inspect','--format','{{json .Mounts}}',cid])))
        for rel in candidates:
            p = ROOT / rel
            if not p.exists():
                report['skipped'].append(dict(path=rel,reason='already absent'))
                continue
            if not allowed(ROOT,rel,refs):
                raise ValueError('Protected or non-allowlisted path: ' + rel)
            if any(Path(m['Source']) == p or Path(m['Source']) in p.parents or p in Path(m['Source']).parents for m in mounts if m.get('Source')):
                report['skipped'].append(dict(path=rel,reason='Docker mount in existing container'))
                continue
            size = int(call(['du','-k','-s',str(p)]).split()[0]) * 1024
            item = dict(path=rel,allocated_bytes=size,action='proposed')
            report['filesystem'].append(item)
            if a.apply:
                if not allowed(ROOT,rel,references(ROOT)):
                    raise ValueError('Path protection changed')
                shutil.rmtree(p)
                item['action'] = 'deleted'
        if a.docker:
            cp = json.loads((ROOT/'execution/CHECKPOINT.json').read_text())
            protected = set()
            for x in cp.get('active_resources',[]):
                protected.update(v for v in x.values() if isinstance(v,str))
            def protect(value):
                if isinstance(value,str): protected.add(value)
                elif isinstance(value,dict):
                    for v in value.values(): protect(v)
                elif isinstance(value,list):
                    for v in value: protect(v)
            protect(cp.get('active_release'))
            protect(json.loads((ROOT/'execution/STATE.json').read_text()).get('active_resources',[]))
            now = dt.datetime.now(dt.timezone.utc)
            for kind, listing in [('container',['docker','ps','-aq']),('network',['docker','network','ls','-q']),('volume',['docker','volume','ls','-q'])]:
                for identity in call(listing).split():
                    obj = inspect_resource(kind,identity,call)
                    name = obj.get('Name',identity).lstrip('/')
                    labels = obj.get('Config',{}).get('Labels',{}) if kind == 'container' else obj.get('Labels',{})
                    if not disposable(labels or {},name,protected):
                        continue
                    created = obj.get('Created') or obj.get('CreatedAt')
                    try:
                        age = (now - dt.datetime.fromisoformat(created.replace('Z','+00:00'))).total_seconds()/3600
                    except (ValueError,TypeError,AttributeError):
                        continue
                    if age < a.min_age_hours:
                        continue
                    if kind == 'container':
                        # Historical stopped fixture data also needs explicit disposable labels.
                        if obj['State']['Status'] not in ['exited','dead','created']:
                            continue
                        unused = True
                    elif kind == 'network':
                        unused = not obj.get('Containers')
                    else:
                        unused = not call(['docker','ps','-aq','--filter','volume='+name]).strip()
                    if unused:
                        item = dict(kind=kind,id=identity,name=name,age_hours=age,action='proposed')
                        report['docker'].append(item)
                        if a.apply:
                            # No force flag: Docker refuses newly referenced resources.
                            call(['docker',kind,'rm',identity])
                            item['action']='deleted'
            report['docker_disk_usage'] = call(['docker','system','df'])
        report['status'] = 'passed'
    except Exception as e:
        report['errors'].append(type(e).__name__ + ': ' + str(e))
        report['status'] = 'failed'
    finally:
        report.update(free_bytes_before=before,free_bytes_after=shutil.disk_usage(ROOT).free,inputs_sha256={'scripts/maintenance/cleanup.py':sha(Path(__file__))})
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
        if lock:
            lock.close()
    print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),deleted_directories=sum(x['action']=='deleted' for x in report['filesystem']),deleted_docker_resources=sum(x['action']=='deleted' for x in report['docker']),errors=report['errors']),indent=2))
    return bool(report['errors'])


if __name__ == '__main__':
    sys.exit(main())
