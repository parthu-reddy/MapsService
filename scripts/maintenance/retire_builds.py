#!/usr/bin/env python3
"""Audit and retire exact old successful unreferenced generated executables."""
from pathlib import Path
import argparse
import collections
import datetime as dt
import fcntl
import json
import os
import re
import shutil
import stat
import subprocess
import time

import cleanup
import reclaim_builds as reclaim

ROOT = Path(__file__).resolve().parents[2]
STAMP = r'\d{8}T\d{6}\.\d{6}Z'
PATH = re.compile(
    rf'^\.tools/(?:mapexperience|directions-browser)/({STAMP})/maps-(?:assets|public|edge)$'
    rf'|^\.tools/P(?:03|04|05|06|07|08|09|10|11|12|13)/[a-z][a-z0-9-]*/({STAMP})/'
    r'(?:maps-[a-z][a-z0-9-]*|[a-z][a-z0-9_]*\.test)$'
    rf'|^\.tools/P03/repository-hygiene/({STAMP})/native/image/maps-(?:db|edge|spatial|routing|probe)$'
)


def eligible(root, name, now=None, *, after_build=False):
    """No directories, sources, toolchains, evidence, links, or recent outputs."""
    match = PATH.fullmatch(name)
    if not match:
        return False
    path = root / name
    try:
        info = path.lstat()
        return (all(not p.is_symlink() for p in [path, *path.parents] if p != root.parent)
                and stat.S_ISREG(info.st_mode) and bool(info.st_mode & 0o111)
                and info.st_uid == os.getuid() and info.st_nlink == 1
                and not (getattr(info, 'st_flags', 0) & ~0x40)
                and (now or time.time()) - info.st_mtime >= (0 if after_build else 86400))
    except OSError:
        return False


def success(report):
    return (isinstance(report, dict) and not report.get('errors') and bool(report.get('finished_at_utc'))
            and (report.get('status') == 'passed' or report.get('passed') is True
                 or str(report.get('outcome', '')).startswith('passed')))


def recorded_hash(report, name):
    def mapping(key):
        value = report.get(key)
        return value if isinstance(value, dict) else {}
    value = mapping('build_sha256').get(name)
    value = value or mapping('binary_sha256').get(Path(name).name)
    context = mapping('actual_build_context').get(Path(name).name, {})
    value = value or (context.get('sha256') if isinstance(context, dict) else None)
    return value if isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value) else None


def protected_by(name, refs):
    return name in refs or any(str(parent) in refs for parent in Path(name).parents)


def run_key(name):
    parts = Path(name).parts
    index = next(i for i, part in enumerate(parts) if re.fullmatch(STAMP, part))
    return str(Path(*parts[:index])), parts[index]


def protected_refs(root):
    refs = cleanup.references(root)
    for name in ('execution/STATE.json', 'execution/CHECKPOINT.json'):
        data = json.loads((root / name).read_text())
        for value in reclaim.strings(data):
            if value.startswith('.tools/'):
                refs.add(value.rstrip('/'))
    return {n.rstrip('/') for n in refs if n.startswith('.tools/')}


def mounts(root):
    endpoint = subprocess.check_output(
        ['docker', 'context', 'inspect', '--format', '{{.Endpoints.docker.Host}}'], text=True).strip()
    if not endpoint.startswith('unix://') or os.environ.get('DOCKER_HOST') or os.environ.get('DOCKER_CONTEXT'):
        raise ValueError('require_local_docker_context')
    ids = subprocess.check_output(['docker', 'ps', '-aq'], text=True).split()
    rows = subprocess.check_output(['docker', 'inspect', '--format', '{{json .Mounts}}', *ids], text=True) if ids else ''
    result = set()
    for row in rows.splitlines():
        for mount in json.loads(row):
            if mount.get('Type') != 'bind':
                continue
            path = Path(mount['Source'].removeprefix('/host_mnt'))
            if path.is_relative_to(root):
                result.add(str(path.relative_to(root)))
    return result


def successful_successor(root, name):
    """A newer executable of the same owner/name must itself be certified."""
    group, stamp = run_key(name)
    parts = Path(name).parts
    index = next(i for i, part in enumerate(parts) if re.fullmatch(STAMP, part))
    tail = '/'.join(parts[index+1:])
    for path in sorted((root/group).glob('*/'+tail), reverse=True):
        newer = str(path.relative_to(root))
        if not PATH.fullmatch(newer) or run_key(newer)[1] <= stamp or not eligible(root, newer, after_build=True):
            continue
        receipts = list((root/'evidence').glob('P*/*/'+run_key(newer)[1]+'/report.json'))
        if len(receipts) != 1 or receipts[0].is_symlink() or receipts[0].stat().st_size > 8*1024**2:
            continue
        receipt = receipts[0]
        report = json.loads(receipt.read_text())
        digest = recorded_hash(report, newer)
        before = reclaim.fingerprint(path)
        if success(report) and digest and reclaim.sha(path) == digest and reclaim.fingerprint(path) == before:
            return newer
    return None


def candidates(root, refs, *, after_build=False):
    paths = []
    for directory in ('mapexperience', 'directions-browser'):
        paths.extend((root / '.tools' / directory).glob('*/maps-*'))
    for phase in range(3, 14):
        base = root / '.tools' / f'P{phase:02d}'
        paths.extend(base.glob('*/*/maps-*'))
        paths.extend(base.glob('*/*/*.test'))
    paths.extend((root / '.tools/P03/repository-hygiene').glob('*/native/image/maps-*'))
    by_stamp = collections.defaultdict(list)
    for path in paths:
        name = str(path.relative_to(root))
        match = PATH.fullmatch(name)
        if match:
            by_stamp[next(g for g in match.groups() if g)].append(name)
    reports = collections.defaultdict(list)
    # Only final owner reports; never read/alter browser payloads or evidence trees.
    for path in (root / 'evidence').glob('P*/*/*/report.json'):
        if path.parent.name in by_stamp:
            reports[path.parent.name].append(path)
    items = []
    reasons = collections.Counter()
    latest = {}
    for name in sorted(n for names in by_stamp.values() for n in names):
        group, stamp = run_key(name)
        latest[group] = max(latest.get(group, ''), stamp)
    for stamp, names in sorted(by_stamp.items()):
        receipts = reports.get(stamp, [])
        if len(receipts) != 1 or receipts[0].is_symlink() or receipts[0].stat().st_size > 8 * 1024**2:
            reasons['missing_or_ambiguous_receipt'] += len(names)
            continue
        receipt = receipts[0]
        report = json.loads(receipt.read_text())
        if not success(report):
            reasons['failed_unfinished_or_unknown_outcome'] += len(names)
            continue
        receipt_hash = reclaim.sha(receipt)
        for name in sorted(names):
            if not eligible(root, name, after_build=after_build):
                reasons['recent_or_unsafe'] += 1
                continue
            # Keep the latest runtime for every exact fixture owner.
            group, current_stamp = run_key(name)
            if current_stamp == latest[group]:
                reasons['latest_owner_runtime'] += 1
                continue
            if protected_by(name, refs):
                reasons['canonical_or_active_reference'] += 1
                continue
            if after_build and not successful_successor(root, name):
                reasons['no_verified_successor'] += 1
                continue
            digest = recorded_hash(report, name)
            if not digest:
                reasons['no_exact_recorded_binary_hash'] += 1
                continue
            path = root / name
            before = reclaim.fingerprint(path)
            if reclaim.sha(path) != digest or reclaim.fingerprint(path) != before:
                reasons['changed_binary'] += 1
                continue
            items.append(dict(relative_path=name, sha256=digest, bytes=path.stat().st_size,
                              fingerprint=before, receipt=str(receipt.relative_to(root)),
                              receipt_sha256=receipt_hash))
    return items, dict(reasons)


def remove_one(root, item, refs, *, after_build=False):
    name = item['relative_path']
    path = root / name
    if not eligible(root, name, after_build=after_build) or protected_by(name, refs):
        raise ValueError('path_no_longer_disposable')
    receipt = root / item['receipt']
    if (not re.fullmatch(rf'evidence/P\d{{2}}/[A-Za-z0-9_-]+/{STAMP}/report\.json', item['receipt'])
            or receipt.is_symlink() or reclaim.sha(receipt) != item['receipt_sha256']):
        raise ValueError('receipt_changed')
    report = json.loads(receipt.read_text())
    if not success(report) or recorded_hash(report, name) != item['sha256']:
        raise ValueError('successful_receipt_required')
    if list(reclaim.fingerprint(path)) != list(item['fingerprint']) or reclaim.sha(path) != item['sha256']:
        raise ValueError('binary_changed')
    if list(reclaim.fingerprint(path)) != list(item['fingerprint']):
        raise ValueError('binary_changed_during_hash')
    if after_build and not successful_successor(root, name):
        raise ValueError('verified_successor_required')
    path.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--approved-report', type=Path)
    parser.add_argument('--after-build', action='store_true', help='Retire recent builds only after an exact newer successful replacement is verified')
    args = parser.parse_args()
    if args.apply and not args.approved_report:
        parser.error('--apply requires an exact reviewed --approved-report')
    started = time.monotonic()
    rid = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = ROOT / 'evidence/maintenance/build-retirement' / rid
    out.mkdir(parents=True)
    report = dict(status='running', operation='retire_unused_builds', stage='preflight', run_id=rid, apply=args.apply, after_build=args.after_build,
                  root=str(ROOT), items=[], deleted=[], skipped={}, errors=[],
                  free_bytes_before=shutil.disk_usage(ROOT).free,
                  scope='Only 24-hour-old hash-verified executables of successful test runs; preserve current proof inputs/artifacts, failed runs, latest owner runtimes, all evidence/data/uploads/toolchains/active services and shared Docker cache.')
    if args.after_build:
        report['scope'] = 'User-authorized build-completion retirement: exact newer successful replacement required instead of 24-hour age. All ownership, proof/reference, failed-run, latest-runtime, mount/open-file, hash and idle fences remain.'
    locks = []
    def write():
        report.update(elapsed_seconds=round(time.monotonic()-started, 3),
                      free_bytes_after=shutil.disk_usage(ROOT).free)
        report['observed_free_bytes_change'] = report['free_bytes_after'] - report['free_bytes_before']
        report['deleted_logical_bytes'] = sum(x['bytes'] for x in report['deleted'])
        report['inputs_sha256'] = {str(p.relative_to(ROOT)): reclaim.sha(p) for p in
                                  (Path(__file__), ROOT/'scripts/maintenance/cleanup.py', ROOT/'scripts/maintenance/reclaim_builds.py')}
        (out/'report.json').write_text(json.dumps(report, indent=2)+'\n')
    try:
        for name in ('maintenance-auto.lock', 'maintenance-cleanup.lock'):
            lock = (ROOT/'.tools'/name).open('a')
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            locks.append(lock)
        if reclaim.busy(ROOT):
            raise ValueError('active_workspace_runner')
        refs = protected_refs(ROOT) | mounts(ROOT)
        report['stage'] = 'candidate_selection'
        if args.apply:
            proposal = json.loads(args.approved_report.read_text())
            if proposal.get('root') != str(ROOT) or proposal.get('status') != 'passed' or proposal.get('apply') is not False:
                raise ValueError('unpassed_or_foreign_audit')
            if bool(proposal.get('after_build')) != args.after_build:
                raise ValueError('audit_retention_mode_differs')
            report['approved_report'] = str(args.approved_report)
            report['approved_report_sha256'] = reclaim.sha(args.approved_report)
            items = proposal['items']
        else:
            items, report['skipped'] = candidates(ROOT, refs, after_build=args.after_build)
        report['items'] = items
        report['candidate_logical_bytes'] = sum(x['bytes'] for x in items)
        write()
        report['stage'] = 'open_file_fence'
        opened = reclaim.active_paths([ROOT/x['relative_path'] for x in items])
        for start in range(0, len(items), 50):
            if reclaim.busy(ROOT):
                raise ValueError('active_workspace_runner')
            fresh_refs = protected_refs(ROOT) | mounts(ROOT)
            batch = items[start:start+50]
            opened |= reclaim.active_paths([ROOT/x['relative_path'] for x in batch])
            for item in batch:
                if str(ROOT/item['relative_path']) in opened or protected_by(item['relative_path'], fresh_refs):
                    report['skipped']['opened_or_newly_protected'] = report['skipped'].get('opened_or_newly_protected', 0)+1
                    continue
                if args.apply:
                    report['stage'] = 'verified_unlink'
                    remove_one(ROOT, item, fresh_refs, after_build=args.after_build)
                    report['deleted'].append({k:item[k] for k in ('relative_path', 'sha256', 'bytes', 'receipt')})
            write()
            print(json.dumps(dict(operation=report['operation'], run_id=rid, stage='apply' if args.apply else 'audit',
                                  checked=min(start+50,len(items)), deleted=len(report['deleted']),
                                  elapsed_seconds=round(time.monotonic()-started,3))), flush=True)
        report.update(status='passed', stage='completed')
    except Exception as error:
        report['status'] = 'deferred' if str(error) in ('active_workspace_runner','process_visibility_incomplete','open_file_visibility_incomplete') or isinstance(error, BlockingIOError) else 'failed'
        report['errors'].append(str(error) if isinstance(error, (ValueError, reclaim.Refusal)) else type(error).__name__)
    finally:
        write()
        for lock in reversed(locks):
            lock.close()
    print(json.dumps({k:report[k] for k in ('status','candidate_logical_bytes','deleted_logical_bytes','free_bytes_before','free_bytes_after','errors') if k in report}
                     | dict(evidence=str((out/'report.json').relative_to(ROOT)), deleted_files=len(report['deleted'])), indent=2))
    return report['status'] == 'failed'


if __name__ == '__main__':
    raise SystemExit(main())
