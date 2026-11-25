#!/usr/bin/env python3
"""Build a reviewed transfer plan of cold Maps data for evidence_archive.py move.

This encodes the external-archive decision of 3 November 2026
(docs/development/EVIDENCE-ARCHIVE.md) so it can be repeated at every idle
boundary instead of being rewritten by hand. The planner never moves or deletes
anything. It writes plan.json and summary.json; the operator reviews the summary
and runs:

    python3 scripts/maintenance/evidence_archive.py move --plan PLAN --plan-sha256 SHA

A file is a candidate only when it is a regular, single-link, non-symlink file
under an archivable root (evidence/**, or a timestamped run directory under a
cold .tools build root) that is old enough and large enough. Everything below is
kept on the SSD, and the summary counts each reason:

- git-tracked files (moving them would delete tracked repository content);
- every evidence/.tools path named by execution/STATE.json, CHECKPOINT.json,
  CURRENT-BATCH.json or a canonical manifest they reference, and those manifests;
- Docker mount sources of every container, running or stopped;
- paths listed by small .tools/*.txt|*.json pointer files;
- paths named by the served configuration under the active runtime bases;
- targets of symlinks inside the consumer directories (dependency clones that
  link into this workspace);
- the newest generation of every run family (current/static prerequisites);
- files open by any process;
- files modified within --min-age-hours;
- the archive's own receipts, and any path whose file or directory names look
  private or credential-like.

Any probe that cannot run (git, docker, lsof) stops the planner: a partial view
of what is in use must never produce a plan.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import plistlib
import re
import stat
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evidence_archive  # noqa: E402

STORAGE = '/Volumes/Parthu/MapsService-Archives/MapsService.nosync'
VOLUME = '/Volumes/Parthu'
RUN = re.compile(r'^(20\d{6}T[^/]+|test-[0-9a-f]{10})$')
SKIP_DIRS = {'node_modules', '.git', 'private', 'secrets'}
SENSITIVE = ('secret', 'credential', 'password', 'token', 'dsn', 'private', 'key')
EVIDENCE_MIN_BYTES = 256 * 1024
TOOLS_MIN_BYTES = 1024 * 1024
# The archive's own transfer receipts stay local so a move can be audited offline.
RECEIPT_DIRS = ('evidence/maintenance/external-archive', 'evidence/maintenance/external-workspace')
ACTIVE_CONFIG_BASES = ('.tools/regional/functional-map', '.tools/national/india-preview',
                       '.tools/national/india-routing/runtime', '.tools/national/country-preview-native')
CONTROL_FILES = ('execution/STATE.json', 'execution/CHECKPOINT.json', 'execution/CURRENT-BATCH.json')


class PlanError(Exception):
    pass


def run(args, cwd=None):
    try:
        proc = subprocess.run(args, cwd=cwd, capture_output=True, timeout=300)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise PlanError(f'probe_failed:{args[0]}:{type(exc).__name__}') from None
    if proc.returncode != 0:
        raise PlanError(f'probe_failed:{args[0]}:exit_{proc.returncode}')
    return proc.stdout


class Protection:
    """Paths kept on the SSD, each with the first reason that protected it."""

    def __init__(self, root):
        self.root = root
        self.files = {}
        self.dirs = {}

    def add(self, value, why):
        if not isinstance(value, str) or '\n' in value:
            return
        if value.startswith('/host_mnt/'):
            value = value[len('/host_mnt'):]
        prefix = str(self.root) + '/'
        if value.startswith(prefix):
            value = value[len(prefix):]
        value = value.rstrip('/')
        if not value.startswith(('.tools/', 'evidence/')):
            return
        path = self.root / value
        if path.is_dir():
            self.dirs.setdefault(value, why)
        elif path.is_file() or path.is_symlink():
            self.files.setdefault(value, why)

    def strings(self, value, why):
        if isinstance(value, str):
            self.add(value, why)
        elif isinstance(value, dict):
            for key, item in value.items():
                self.add(key, why)
                self.strings(item, why)
        elif isinstance(value, list):
            for item in value:
                self.strings(item, why)

    def reason(self, rel):
        if rel in self.files:
            return self.files[rel]
        parts = rel.split('/')
        for n in range(len(parts) - 1, 0, -1):
            why = self.dirs.get('/'.join(parts[:n]))
            if why:
                return why
        return None


def load_json(path):
    try:
        return json.loads(path.read_text())
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None


def protect_control_records(root, protection):
    canonical = []
    references = Protection(root)
    for name in CONTROL_FILES:
        record = load_json(root / name)
        if record is None:
            if name == 'execution/STATE.json':
                raise PlanError('state_unreadable')
            continue
        protection.strings(record, 'control:' + name)
        if name != 'execution/STATE.json':
            continue
        for group in ('work_packages', 'scenarios'):
            for key, row in (record.get(group) or {}).items():
                manifest = row.get('evidence_path') if isinstance(row, dict) else None
                if manifest and (root / manifest).is_file():
                    protection.add(manifest, 'canonical:' + key)
                    body = load_json(root / manifest)
                    if body is not None:
                        references.strings(body, 'canonical:' + key)
                        canonical.append(manifest)
    # review_maps_core.Files resolves catalogued evidence/ paths from the archive and
    # still checks their SHA-256, so evidence a receipt references may move. The
    # manifests themselves (protected above) and every .tools path stay local.
    for table in ('files', 'dirs'):
        for rel, why in getattr(references, table).items():
            if rel.startswith('.tools/'):
                getattr(protection, table).setdefault(rel, why)
    return sorted(set(canonical))


def protect_docker_mounts(protection, docker):
    ids = run([docker, 'ps', '-aq']).decode().split()
    if not ids:
        return 0
    rows = json.loads(run([docker, 'inspect', *ids]))
    for row in rows:
        for mount in row.get('Mounts') or []:
            protection.add(mount.get('Source'), 'docker_mount:' + row.get('Name', '').lstrip('/'))
    return len(rows)


def protect_pointers_and_config(root, protection):
    for path in sorted((root / '.tools').glob('*')):
        if path.is_file() and path.suffix in ('.txt', '.json') and path.stat().st_size < 2048:
            try:
                text = path.read_text()
            except UnicodeError:
                continue
            for line in text.splitlines():
                protection.add(line.strip(), 'pointer:' + path.name)
            body = load_json(path)
            if body is not None:
                protection.strings(body, 'pointer:' + path.name)
    for base in ACTIVE_CONFIG_BASES:
        if (root / base).is_dir():
            protection.add(base, 'active_runtime_base')


def protect_consumer_links(root, protection, consumers):
    """Protect what dependency clones link to; a moved target breaks their tools."""
    count = 0
    for consumer in consumers:
        for parent, dirs, files in os.walk(consumer):
            dirs[:] = [d for d in dirs if d not in ('node_modules', '.git')]
            for name in dirs + files:
                path = Path(parent) / name
                if path.is_symlink():
                    target = os.path.realpath(path)
                    if target.startswith(str(root) + '/'):
                        protection.add(target, 'consumer_link:' + str(path))
                        count += 1
    return count


def open_files(root, lsof):
    """Return every path under root that any process holds open."""
    proc = subprocess.run([lsof, '-n', '-P', '-F', 'n', '+c', '0'], capture_output=True, timeout=300)
    # lsof exits 1 when some processes cannot be inspected; it still lists the rest.
    if proc.returncode not in (0, 1) or not proc.stdout:
        raise PlanError(f'probe_failed:lsof:exit_{proc.returncode}')
    prefix = str(root) + '/'
    held = set()
    for line in proc.stdout.decode(errors='replace').splitlines():
        if line.startswith('n' + prefix):
            held.add(line[1 + len(prefix):])
    return held


def allowed(rel):
    try:
        evidence_archive.relative(rel)
    except ValueError:
        return False
    return True


def run_families(root, bases):
    """Return (run directories, newest run per family)."""
    runs, newest = [], set()
    for base in bases:
        for parent, dirs, _ in os.walk(root / base):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not (Path(parent) / d).is_symlink()]
            family = [Path(parent) / d for d in dirs if RUN.match(d)]
            if family:
                # Timestamped run names sort by creation time. Directory mtime is not used:
                # it changes whenever files are added or archived, so an old run could
                # look newest. test-<hash> families have no ordered name; use mtime there.
                stamped = [p for p in family if p.name.startswith('20')]
                latest = max(stamped, key=lambda p: p.name) if stamped else max(family, key=lambda p: p.stat().st_mtime_ns)
                newest.add(str(latest.relative_to(root)))
                runs.extend(family)
    return runs, newest


def build(root, now, min_age_hours, consumers=(), docker='docker', lsof='lsof', storage=STORAGE, volume_uuid=None):
    root = Path(root).resolve()
    protection = Protection(root)
    tracked = set(run(['git', 'ls-files', '-z', '--', 'evidence', '.tools'], cwd=root).decode().split('\0')) - {''}
    canonical = protect_control_records(root, protection)
    containers = protect_docker_mounts(protection, docker)
    protect_pointers_and_config(root, protection)
    links = protect_consumer_links(root, protection, consumers)
    for name in RECEIPT_DIRS:
        protection.add(name, 'archive_receipts')
    held = open_files(root, lsof)

    evidence_runs, evidence_newest = run_families(root, ['evidence'])
    tool_bases = sorted('.tools/' + r for r in evidence_archive.COLD_BUILD_ROOTS if r != 'security')
    tool_runs, tool_newest = run_families(root, tool_bases)
    for rel in evidence_newest | tool_newest:
        protection.dirs.setdefault(rel, 'newest_run_generation')
    tool_runs.extend((root / '.tools/security/grype-db').glob('grype-db-download*'))

    scopes = [(root / 'evidence', EVIDENCE_MIN_BYTES)] + [(p, TOOLS_MIN_BYTES) for p in sorted(set(tool_runs))]
    cutoff = now - min_age_hours * 3600
    files, kept, by_root, seen = [], {}, {}, set()

    def keep(reason, size):
        n, b = kept.get(reason, (0, 0))
        kept[reason] = (n + 1, b + size)

    for base, minimum in scopes:
        for parent, dirs, names in os.walk(base):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not (Path(parent) / d).is_symlink())
            for name in sorted(names):
                path = Path(parent) / name
                rel = str(path.relative_to(root))
                if rel in seen:
                    continue
                seen.add(rel)
                s = path.lstat()
                if not stat.S_ISREG(s.st_mode):
                    continue
                if s.st_size < minimum:
                    keep('below_size_threshold', s.st_size)
                    continue
                why = protection.reason(rel)
                if rel in tracked:
                    why = 'git_tracked'
                elif rel in held:
                    why = 'open_by_process'
                elif s.st_nlink != 1:
                    why = 'hard_linked'
                elif s.st_mtime > cutoff:
                    why = 'recent'
                elif any(word in part.lower() for part in rel.split('/')[1:] for word in SENSITIVE):
                    why = 'sensitive_name'
                elif not allowed(rel):
                    why = 'outside_archive_allowlist'
                if why:
                    keep(why.split(':')[0], s.st_size)
                    continue
                files.append({'path': rel, 'fingerprint': list(evidence_archive.fingerprint(path))})
                key = '/'.join(rel.split('/')[:2])
                by_root[key] = by_root.get(key, 0) + s.st_size
    files.sort(key=lambda item: item['path'])
    logical = sum(item['fingerprint'][2] for item in files)
    plan = {'root': str(root), 'storage': storage, 'volume_uuid': volume_uuid, 'logical_bytes': logical, 'files': files}
    summary = {
        'files': len(files), 'logical_bytes': logical, 'logical_GiB': round(logical / 2**30, 2),
        'by_root_GiB': {k: round(v / 2**30, 2) for k, v in sorted(by_root.items(), key=lambda kv: -kv[1])},
        'kept_on_ssd': {k: {'files': n, 'GiB': round(b / 2**30, 2)} for k, (n, b) in sorted(kept.items())},
        'protected_directories': len(protection.dirs), 'protected_files': len(protection.files),
        'canonical_manifests': len(canonical), 'docker_containers': containers, 'consumer_links': links,
        'open_files': len(held), 'git_tracked': len(tracked), 'min_age_hours': min_age_hours,
    }
    return plan, summary, protection


def volume_identity():
    info = plistlib.loads(run(['diskutil', 'info', '-plist', VOLUME]))
    if info.get('MountPoint') != VOLUME or not info.get('Writable'):
        raise PlanError('external_volume_unavailable')
    return info['VolumeUUID']


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--root', type=Path, default=evidence_archive.ROOT, help='workspace whose cold data is planned')
    ap.add_argument('--min-age-hours', type=float, default=48)
    ap.add_argument('--consumer', action='append', type=Path, default=[],
                    help='directory whose symlinks into the workspace must keep resolving (repeatable)')
    ap.add_argument('--out', type=Path, help='output directory (default evidence/maintenance/external-archive/<UTC stamp>)')
    args = ap.parse_args(argv)
    started = time.monotonic()
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    root = args.root.resolve()
    try:
        uuid = volume_identity()
        plan, summary, _ = build(root, time.time(), args.min_age_hours, args.consumer, volume_uuid=uuid)
    except PlanError as exc:
        print(json.dumps({'operation': 'archive_plan', 'stage': 'probe', 'error': str(exc),
                          'elapsed_seconds': round(time.monotonic() - started, 3)}))
        return 1
    out = args.out or root / 'evidence/maintenance/external-archive' / stamp
    out.mkdir(parents=True, exist_ok=True)
    (out / 'plan.json').write_text(json.dumps(plan, indent=2) + '\n')
    summary['plan_sha256'] = hashlib.sha256((out / 'plan.json').read_bytes()).hexdigest()
    summary['created_at_utc'] = stamp
    summary['elapsed_seconds'] = round(time.monotonic() - started, 3)
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps({'operation': 'archive_plan', 'plan': str(out / 'plan.json'), **summary}, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
