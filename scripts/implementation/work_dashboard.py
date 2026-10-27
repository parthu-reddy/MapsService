#!/usr/bin/env python3
"""Build/serve the local work atlas, or supervise a session-associated job."""
from pathlib import Path
import argparse, datetime as dt, json, os, re, secrets, shutil, signal, subprocess, sys, time

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / '.tools/work-dashboard'
GO = ROOT / '.tools/go/go1.27.2-darwin-arm64/go/bin/go'
sys.path.insert(0, str(ROOT / 'scripts/dev'))
from owned_process import run as owned_run, install_cancellation
sys.path.insert(0, str(ROOT / 'scripts/implementation'))
from fixture_diagnostics import stage_event

def now(): return dt.datetime.now(dt.timezone.utc).isoformat()
def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, indent=2) + '\n')
    temporary.replace(path)

def env():
    return dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off', GOFLAGS='-mod=readonly',
                GOPATH=str(ROOT / '.tools/go-path'), GOCACHE=str(ROOT / '.tools/go-cache'), GOMAXPROCS='2')

def build():
    public = RUNTIME / 'public'
    public.mkdir(parents=True, exist_ok=True)
    commands = [
        ['node', str(ROOT / 'apps/web/node_modules/typescript/bin/tsc'),
         str(ROOT / 'tools/work-dashboard/web/main.ts'), '--target', 'ES2022', '--module', 'ES2022',
         '--lib', 'ES2022,DOM,DOM.Iterable', '--strict', '--noUnusedLocals', '--noUnusedParameters',
         '--skipLibCheck', '--outDir', str(public)],
        [str(GO), 'build', '-o', str(RUNTIME / 'maps-work-dashboard'), './cmd/maps-work-dashboard']]
    for command in commands:
        result = owned_run(command, cwd=ROOT, env=env(), timeout=120, grace=5)
        if result.returncode:
            sys.stderr.write(result.stdout + result.stderr)
            raise RuntimeError('dashboard_build_failed')
    for name in ['index.html', 'style.css']:
        shutil.copyfile(ROOT / 'tools/work-dashboard/web' / name, public / name)

def export_sessions():
    """Consume sanitized Codex list_threads JSON on stdin; no app database reads."""
    value = json.load(sys.stdin)
    rows = value.get('pinnedThreads', []) + value.get('threads', [])
    sessions, seen = [], set()
    for row in rows:
        if row.get('cwd', '').rstrip('/') != str(ROOT) or row['id'] in seen:
            continue
        seen.add(row['id'])
        sessions.append(dict(id=row['id'], title=row.get('title', ''), status=row.get('status', 'unknown'),
                             updated_at=dt.datetime.fromtimestamp(row['updatedAt'], dt.timezone.utc).isoformat()
                             if row.get('updatedAt') else None))
    write(RUNTIME / 'sessions.json', dict(observed_at=now(), sessions=sessions,
          coverage='Up to 50 recent chats plus pinned chats from the Codex app; older active chats may be outside this snapshot.'))
    print(json.dumps(dict(status='exported', sessions=len(sessions))))

def job(args):
    if not re.fullmatch(r'[a-zA-Z0-9_-]{1,100}', args.session_id):
        raise ValueError('invalid_session_id')
    if not args.command or args.command[0] != '--' or len(args.command) < 2:
        raise ValueError('command_required_after_separator')
    if any(not re.fullmatch(r'P\d{2}-W\d{2}', w) for w in args.work):
        raise ValueError('invalid_work_id')
    rid = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    receipt = ROOT / 'evidence/P03/dashboard-jobs' / rid
    receipt.mkdir(parents=True)
    path = RUNTIME / 'jobs' / (rid + '.json')
    record = dict(id=rid, title=args.title[:160], session_id=args.session_id,
                  work_ids=args.work, state='starting', stage='command', started_at=now(),
                  heartbeat_at=now(), pid=None, evidence=str(receipt.relative_to(ROOT)))
    write(path, record)
    started = time.monotonic()
    child = None
    install_cancellation()
    try:
        # The dashboard registry never stores arbitrary command arguments.
        child = subprocess.Popen(args.command[1:], cwd=ROOT, start_new_session=True)
        # Fresh supervisor heartbeats identify this process instance even when
        # the host sandbox prevents ps. Never infer ownership from a PID alone.
        record.update(pid=child.pid, state='running', instance=secrets.token_hex(16))
        stage_event(receipt, rid, 'command', 'started', operation='work_dashboard_job')
        while child.poll() is None:
            record['heartbeat_at'] = now()
            write(path, record)
            time.sleep(1)
        record.update(state='passed' if child.returncode == 0 else 'failed', exit_code=child.returncode)
    except BaseException as failure:
        cancelled = isinstance(failure, (KeyboardInterrupt, RuntimeError)) and (isinstance(failure, KeyboardInterrupt) or str(failure).startswith('Owned fixture cancelled'))
        record.update(state='cancelled' if cancelled else 'failed', exit_code=130 if cancelled else 1, error_kind='cancelled' if cancelled else 'supervision_failed')
        raise
    finally:
        if child is not None:
            # Retire this exact owned group on success, failure and cancellation.
            try: os.killpg(child.pid, signal.SIGTERM)
            except ProcessLookupError: pass
            except PermissionError: record['cleanup_status']='permission_denied'
            try: child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                try: os.killpg(child.pid, signal.SIGKILL)
                except ProcessLookupError: pass
                except PermissionError: record['cleanup_status']='permission_denied'
                child.wait(timeout=3)
            try: os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError: pass
            except PermissionError: record['cleanup_status']='permission_denied'
        record.update(heartbeat_at=now(), finished_at=now(), elapsed_seconds=round(time.monotonic()-started, 3))
        write(path, record)
        write(receipt / 'report.json', record)
        stage_event(receipt, rid, 'command', 'completed', operation='work_dashboard_job',
                    elapsed_seconds=record['elapsed_seconds'], exit_code=record.get('exit_code', 130),
                    error_kind='none' if record['state']=='passed' else 'cancelled' if record['state']=='cancelled' else 'command_failed')
    return record.get('exit_code', 1)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    sub.add_parser('build')
    serve = sub.add_parser('serve'); serve.add_argument('--port', type=int, default=8820); serve.add_argument('--no-build', action='store_true')
    sub.add_parser('export-sessions')
    wrapped = sub.add_parser('job'); wrapped.add_argument('--session-id', required=True); wrapped.add_argument('--title', required=True); wrapped.add_argument('--work', action='append', default=[]); wrapped.add_argument('command', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if args.action == 'export-sessions': export_sessions(); return 0
    if args.action == 'job': return job(args)
    install_cancellation()
    if args.action == 'build' or not args.no_build: build()
    if args.action == 'serve':
        os.execv(str(RUNTIME/'maps-work-dashboard'), [str(RUNTIME/'maps-work-dashboard'), '--root', str(ROOT), '--port', str(args.port)])
    return 0

if __name__ == '__main__':
    try: raise SystemExit(main())
    except (RuntimeError, ValueError, OSError):
        print(json.dumps(dict(operation='work_dashboard', stage='runner', error_kind='command_failed')), file=sys.stderr)
        raise SystemExit(1)
