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
import shlex
import subprocess
import sys
import tempfile
import stat
import time

ROOT = Path(__file__).resolve().parents[2]
CACHES = {'.tools/go-cache', '.tools/npm-cache', '.tools/pip-cache'}
SCHEMA = re.compile(r'^\.tools/P(?:09|10|11|12|13)/[A-Za-z0-9_-]+/\d{8}T\d{6}\.\d{6}Z/schema/node_modules$')
TOOL_RUNTIME_SHA256 = {
    'trusted-worker.js': '79e4b531950976c1924a43be245cdc38066a611876b3a27f2d5ff097fb76a2d8',
    'kernel.js': 'd8cc1d07dab419b63afab8c694c43c2e73b4f0393bc50f3ec0bb85d049397e3a',
}


def retained_preview_process(root, argv, pid):
    """Exempt only a fresh registered supervisor of exact read-only children."""
    if not pid or len(argv) < 3 or not Path(argv[0]).name.lower().startswith('python'):
        return False
    root = root.resolve()
    def fresh(path):
        if path.is_symlink() or not path.resolve().is_relative_to(root) or path.stat().st_uid != os.getuid():
            raise ValueError('unsafe_runtime_record')
        row = json.loads(path.read_text())
        age = (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(row['heartbeat_at'])).total_seconds()
        if not -5 <= age <= 15:
            raise ValueError('stale_runtime_record')
        return row
    def child(identity, expected):
        if not isinstance(identity, int) or identity <= 0:
            return False
        result = subprocess.run(['ps', '-p', str(identity), '-o', 'ppid=,command='], capture_output=True, text=True, timeout=5)
        fields = result.stdout.strip().split(None, 1)
        return result.returncode == 0 and len(fields) == 2 and fields[0] == str(pid) and shlex.split(fields[1]) == expected
    try:
        phone = ['scripts/regional/phone_preview.py', 'serve']
        if argv[1:] in [phone, [str(root / phone[0]), 'serve']]:
            row = fresh(root / '.tools/regional/phone-preview/state.json')
            if row.get('status') != 'running' or row.get('supervisor_pid') != pid:
                return False
            pin = json.loads((root / 'config/toolchain/cloudflared.json').read_text())
            tunnel = [str(root / '.tools/cloudflared' / pin['version'] / 'cloudflared'), 'tunnel', '--config', str(root / '.tools/regional/phone-preview/empty.yml'), '--no-autoupdate', '--url', 'http://127.0.0.1:8840', '--protocol', 'http2', '--metrics', '127.0.0.1:18840']
            return child(row.get('application_pid'), [str(root / '.tools/regional/phone-preview/maps-release')]) and child(row.get('tunnel_pid'), tunnel)
        script = 'scripts/implementation/work_dashboard.py'
        if argv[1] not in [script, str(root / script)] or argv[2] != 'job' or argv[-5:] != ['--', 'python3', script, 'serve', '--no-build']:
            return False
        if argv.count('--session-id') != 1:
            return False
        session = argv[argv.index('--session-id') + 1]
        for path in (root / '.tools/work-dashboard/jobs').glob('*.json'):
            try:
                row = fresh(path)
                if row.get('state') == 'running' and row.get('session_id') == session and re.fullmatch(r'[a-f0-9]{32}', row.get('instance', '')) and child(row.get('pid'), [str(root / '.tools/work-dashboard/maps-work-dashboard'), '--root', str(root), '--port', '8820']):
                    return True
            except (OSError, ValueError, KeyError, TypeError):
                continue
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired):
        return False
    return False


def non_build_process(root, argv, pid=None):
    """Recognize exact read-only previews/tool providers, never generic Node/Python."""
    if not argv:
        return False
    if retained_preview_process(root, argv, pid):
        return True
    exe = argv[0]
    bundled = {f'/Applications/{app}.app/Contents/Resources/cua_node/bin/node' for app in ['ChatGPT', 'Codex']}
    providers = {f'/Applications/{app}.app/Contents/Resources/cua_node/lib/node_modules/@oai/cua-repl/bin/cua-repl.mjs' for app in ['ChatGPT', 'Codex']}
    if Path(exe).name == 'node' and len(argv) > 1 and argv[1] in providers:
        return True
    # The installed provider now uses one access-guard preload. Recognize only
    # its exact installed path, owner and bytes; arbitrary Node preloads remain
    # build activity. This does not change any filesystem/Docker deletion rule.
    if exe in bundled and len(argv) == 4 and argv[1] == '--import':
        app_root = Path(exe).parents[2]
        provider = str(app_root / 'cua_node/lib/node_modules/@oai/cua-repl/bin/cua-repl.mjs')
        prefix = Path.home() / '.codex/plugins/cache/openai-bundled/unified-computer-use'
        try:
            from urllib.parse import urlsplit, unquote
            u = urlsplit(argv[2])
            wrapper = Path(unquote(u.path))
            if (argv[3] == provider and u.scheme == 'file' and not u.netloc and not u.query and not u.fragment
                    and wrapper.as_uri() == argv[2] and wrapper.name == 'require-browser-access.mjs'
                    and wrapper.parent.parent == prefix and re.fullmatch(r'[0-9]+(?:\.[0-9]+){2}', wrapper.parent.name)
                    and wrapper.resolve() == wrapper and wrapper.is_file() and not wrapper.is_symlink()
                    and wrapper.stat().st_uid == os.getuid() and wrapper.stat().st_size <= 128
                    and sha(wrapper) == 'd314c3f98b63d8c23c9989a3ef9c036e5d0e530d6c4a6a01e4d53da451aba815'):
                return True
        except (OSError, ValueError):
            return False
    if exe in bundled and len(argv) > 2 and argv[1] == '--experimental-vm-modules':
        p = Path(argv[2])
        try:
            if (p.name in TOOL_RUNTIME_SHA256 and p.parent.name.startswith('.tmp')
                    and p.parent.parent.resolve() == Path(tempfile.gettempdir()).resolve()
                    and not p.is_symlink() and p.is_file() and p.stat().st_uid == os.getuid()
                    and p.stat().st_size <= 131072 and sha(p) == TOOL_RUNTIME_SHA256[p.name]):
                return True
        except OSError:
            return False
    if Path(exe).name.lower().startswith('python'):
        args = argv[1:]
        if args[:1] == ['-u']:
            args = args[1:]
        if (len(args) == 7 and args[:2] == ['-m', 'http.server'] and args[2].isdigit()
                and 1 <= int(args[2]) <= 65535 and args[3:6] == ['--bind', '127.0.0.1', '--directory']):
            p = Path(args[6])
            try:
                n = str((p if p.is_absolute() else root / p).resolve().relative_to(root.resolve()))
                # These P02 preview trees are excluded from every cleanup allowlist.
                return (n == '.tools/P02/actual-map-preview' or bool(re.fullmatch(
                    r'\.tools/P02/bengaluru-address/\d{8}T\d{6}\.\d{6}Z/viewer', n))) and (root / n).is_dir()
            except (OSError, ValueError):
                return False
    return False


def sha(p):
    digest = hashlib.sha256()
    with p.open('rb') as source:
        for block in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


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


def cache_candidates(root, rel, refs, keep_since=None):
    """Keep proof files and their parents without pinning an entire cache forever."""
    if rel not in CACHES or not allowed(root, rel, set()):
        raise ValueError('Unsafe cache root')
    if rel in refs:
        return []
    # A descendant of this cache can only be protected by a reference under
    # the same cache prefix. Filter once, preserving exact slash boundaries.
    cache_refs = {name for name in refs if name.startswith(rel + '/')}
    if keep_since is not None:
        # This only adds protection. Keep recent compiler work and its parents
        # while retiring older disposable entries under the same fixed allowlist.
        cache_refs.update(str(p.relative_to(root)) for p in (root / rel).rglob('*')
                          if not p.is_symlink() and p.is_file() and p.stat().st_mtime >= keep_since)
    # Index ancestors once: a retained warm compiler cache can contain many
    # thousands of files. Per-candidate prefix scans would multiply that work.
    protected_parents = set()
    for name in cache_refs:
        parent = Path(name).parent
        while str(parent) != rel and str(parent) != '.':
            protected_parents.add(str(parent))
            parent = parent.parent
    result = []
    def visit(path):
        name = str(path.relative_to(root))
        if path.is_symlink() or name in cache_refs:
            return
        children = name in protected_parents
        if not children:
            result.append(path)
        elif path.is_dir():
            for child in sorted(path.iterdir()):
                visit(child)
    for child in sorted((root / rel).iterdir()):
        visit(child)
    return result


def allocated_bytes(path):
    info = path.lstat()
    if stat.S_ISDIR(info.st_mode):
        return info.st_blocks * 512 + sum(allocated_bytes(p) for p in path.iterdir())
    return info.st_blocks * 512


def open_files(paths):
    opened = set()
    for start in range(0, len(paths), 100):
        result = subprocess.run(['lsof','-nP','-Fn','--',*[str(p) for p in paths[start:start+100]]],
                                text=True,capture_output=True,timeout=45)
        if result.returncode not in [0,1] or result.stderr:
            raise RuntimeError('Open-file visibility incomplete')
        opened.update(line[1:] for line in result.stdout.splitlines() if line.startswith('n'))
    return opened


def completed_exports(root, refs):
    """Only successful, exact-hash hygiene exports are disposable scratch."""
    result = []
    for path in sorted((root / '.tools/P03/repository-hygiene').glob('*/image.tar')):
        rel = str(path.relative_to(root))
        if (not re.fullmatch(r'\.tools/P03/repository-hygiene/\d{8}T\d{6}\.\d{6}Z/image\.tar', rel)
                or any(p.is_symlink() for p in [path, *path.parents] if p != root.parent)
                or not path.is_file() or path.stat().st_nlink != 1
                or path.stat().st_uid != os.getuid() or time.time() - path.stat().st_mtime < 3600
                or any(rel == n or rel.startswith(n + '/') for n in refs)):
            continue
        receipt = root / 'evidence/P03/repository-hygiene' / path.parent.name / 'report.json'
        if not receipt.is_file() or receipt.is_symlink():
            continue
        report = json.loads(receipt.read_text())
        digest = report.get('image_export_sha256')
        if (report.get('status') == 'passed' and not report.get('errors')
                and report.get('finished_at_utc') and digest and sha(path) == digest):
            result.append((path, digest))
    return result


def orphaned_controls(obj, root, protected, now, min_age_hours):
    """An old interrupted private test is not an intentionally retained preview."""
    name = obj.get('Name', '').lstrip('/')
    labels = obj.get('Config', {}).get('Labels') or {}
    rid = labels.get('mapsservice.p05.controls', '')
    if (name in protected or not re.fullmatch(r'maps-controls-(?:provider|database)-[0-9a-f]{10}', name)
            or not re.fullmatch(r'\d{8}T\d{6}\.\d{6}Z', rid)):
        return False
    runtime = root / '.tools/P05/controls' / rid
    if (not (runtime / 'fixture.json').is_file()
            or any(p.is_symlink() for p in [runtime, *runtime.parents] if p != root.parent)):
        return False
    try:
        age = (now - dt.datetime.fromisoformat(obj['Created'].replace('Z', '+00:00'))).total_seconds() / 3600
    except (KeyError, TypeError, ValueError):
        return False
    receipt = root / 'evidence/P05/controls-runs' / rid / 'report.json'
    if receipt.exists() and json.loads(receipt.read_text()).get('status') not in ['passed', 'failed']:
        return False
    return age >= min_age_hours


def busy_processes(root):
    # If inspection is unavailable, fail closed rather than guessing idle.
    raw = subprocess.check_output(['ps', '-ww', '-axo', 'pid=,args='], text=True)
    own = {os.getpid(), os.getppid()}
    busy = []
    for line in raw.splitlines():
        fields = line.strip().split(None, 1)
        if len(fields) < 2 or int(fields[0]) in own:
            continue
        pid, args = fields
        argv = shlex.split(args)
        if non_build_process(root, argv, int(pid)):
            continue
        relevant = bool(argv) and bool(re.search(r'(?:^|/)(?:go|node|npm|python[\d.]*)\b', argv[0], re.I))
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
    started = time.monotonic()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--approved-report', type=Path, help='Restrict filesystem cleanup to a reviewed exact path list')
    ap.add_argument('--keep-cache-since', help='Retain cache files modified at/after this timezone-qualified ISO timestamp and their parents')
    ap.add_argument('--docker', action='store_true', help='Include unreferenced old MapsService disposable Docker resources')
    ap.add_argument('--completed-scratch', action='store_true', help='Include exact-hash exports from successful old hygiene tests')
    ap.add_argument('--min-age-hours', type=float, default=24)
    a = ap.parse_args()
    keep_since = None
    if a.keep_cache_since:
        try:
            cutoff = dt.datetime.fromisoformat(a.keep_cache_since)
            if cutoff.tzinfo is None:
                raise ValueError('timezone_required')
            keep_since = cutoff.timestamp()
        except ValueError:
            ap.error('--keep-cache-since requires a timezone-qualified ISO timestamp')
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
            if rel in CACHES and allowed(ROOT, rel, set()):
                fresh_refs = references(ROOT)
                paths = cache_candidates(ROOT, rel, fresh_refs, keep_since=keep_since)
                item = dict(path=rel,allocated_bytes=sum(allocated_bytes(q) for q in paths),action='proposed',
                            retained_references=sorted(n for n in fresh_refs if n == rel or n.startswith(rel + '/')),
                            disposable_entries=len(paths), keep_cache_since=a.keep_cache_since)
                # Apply the same mount fence as whole-directory cleanup.
                if any(Path(m['Source']) == p or Path(m['Source']) in p.parents or p in Path(m['Source']).parents for m in mounts if m.get('Source')):
                    report['skipped'].append(dict(path=rel,reason='Docker mount in existing container'))
                    continue
                report['filesystem'].append(item)
                if a.apply:
                    for q in paths:
                        if q.is_symlink() or any(parent.is_symlink() for parent in q.parents if parent != ROOT.parent):
                            raise ValueError('Cache path changed')
                        if q.is_dir(): shutil.rmtree(q)
                        else: q.unlink()
                    item['action'] = 'deleted_unreferenced_entries'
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
        if a.completed_scratch:
            # Current process/mount/reference fences precede every destructive phase.
            if busy_processes(ROOT):
                raise RuntimeError('Workspace became busy before scratch cleanup')
            exports=completed_exports(ROOT,references(ROOT))
            opened=open_files([path for path,_ in exports])
            for path,digest in exports:
                if str(path) in opened:
                    report['skipped'].append(dict(path=str(path.relative_to(ROOT)),reason='open successful export'))
                    continue
                if any(Path(m['Source']) == path or Path(m['Source']) in path.parents for m in mounts if m.get('Source')):
                    continue
                item=dict(path=str(path.relative_to(ROOT)),allocated_bytes=allocated_bytes(path),sha256=digest,action='proposed_successful_export')
                report['filesystem'].append(item)
                if a.apply:
                    if sha(path) != digest or path.is_symlink():
                        raise ValueError('Scratch export changed before removal')
                    path.unlink()
                    item['action']='deleted_successful_export'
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
                    orphan = kind == 'container' and orphaned_controls(obj,ROOT,protected,now,a.min_age_hours)
                    if not orphan and not disposable(labels or {},name,protected):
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
                        if not orphan and obj['State']['Status'] not in ['exited','dead','created']:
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
                            if orphan:
                                if busy_processes(ROOT):
                                    raise RuntimeError('Workspace became busy before orphan cleanup')
                                fresh=inspect_resource(kind,identity,call)
                                if not orphaned_controls(fresh,ROOT,protected,dt.datetime.now(dt.timezone.utc),a.min_age_hours):
                                    raise ValueError('Orphan ownership changed')
                                if fresh['State']['Status'] == 'running':
                                    call(['docker','stop','--time','10',identity])
                                call(['docker','container','rm','--volumes',identity])
                            else:
                                call(['docker',kind,'rm',identity])
                            item['action']='deleted'
            report['docker_disk_usage'] = call(['docker','system','df'])
        report['status'] = 'passed'
    except Exception as e:
        report['errors'].append(type(e).__name__ + ': ' + str(e))
        report['status'] = 'failed'
    finally:
        report.update(operation='post_test_cleanup',stage=report.get('status','failed'),run_id=stamp,
                      elapsed_seconds=time.monotonic()-started,
                      free_bytes_before=before,free_bytes_after=shutil.disk_usage(ROOT).free,inputs_sha256={'scripts/maintenance/cleanup.py':sha(Path(__file__))})
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
        if lock:
            lock.close()
    print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),deleted_directories=sum(x['action'].startswith('deleted') for x in report['filesystem']),deleted_docker_resources=sum(x['action']=='deleted' for x in report['docker']),errors=report['errors']),indent=2))
    return bool(report['errors'])


if __name__ == '__main__':
    sys.exit(main())
