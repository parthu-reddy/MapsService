"""Retire only exact successful executables/source copies of one owned upgrade run."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import stat
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def retire(root, report, retain_candidate=False):
    if report.get('errors') or report.get('outcome') != 'passed_database_upgrade_rehearsal':
        raise ValueError('unverified_upgrade_run')
    rid = report['run_id']
    if not re.fullmatch(r'\d{8}T\d{6}\.\d{6}Z', rid):
        raise ValueError('invalid_upgrade_identity')
    runtime = root / '.tools/P13/upgrade' / rid
    if report['runtime_directory'] != str(runtime.relative_to(root)) or runtime.resolve() != runtime:
        raise ValueError('unsafe_upgrade_runtime')
    ids = subprocess.check_output(['docker', 'ps', '-aq'], text=True).split()
    mounts = subprocess.check_output(['docker', 'inspect', '--format', '{{json .Mounts}}', *ids], text=True) if ids else ''
    for line in mounts.splitlines():
        for mount in json.loads(line):
            source = Path(mount.get('Source', '').removeprefix('/host_mnt'))
            if source == runtime or source.is_relative_to(runtime):
                raise ValueError('upgrade_runtime_still_mounted')
    binaries = dict(report['binary_sha256'])
    binaries.update(report.get('candidate_binaries_sha256', {}))
    binaries.update(report.get('rolling_binaries_sha256', {}))
    if report.get('candidate_binaries_sha256'):
        binaries['baseline-maps-db'] = binaries['maps-db']
    allowed = {'upgrade.test','rollback.test','maps-db','baseline-maps-release','candidate-maps-db','candidate-maps-release','candidate-rollback.test','baseline-maps-db','rolling.test','baseline-rolling.test','candidate-rolling.test','contract-rolling.test','contract-maps-db'}
    if not set(binaries) <= allowed:
        raise ValueError('unknown_upgrade_executable')
    retained = {'candidate-maps-db', 'candidate-maps-release'} if retain_candidate else set()
    targets = [(runtime/name, digest) for name,digest in binaries.items() if name not in retained]
    previous = {row['path']:row['sha256'] for row in report.get('successful_scratch_cleanup',{}).get('removed',[])}
    source = runtime/'candidate-source'
    source_hashes = report.get('candidate_recipe', {}).get('source_sha256', {})
    if source_hashes and source.exists():
        if source.is_symlink() or any(p.is_symlink() for p in source.rglob('*')):
            raise ValueError('candidate_source_symlink')
        actual = {str(p.relative_to(source)) for p in source.rglob('*') if p.is_file()}
        if actual != set(source_hashes):
            raise ValueError('unexpected_candidate_source_files')
        targets += [(source/name,digest) for name,digest in source_hashes.items()]
    elif source_hashes and any(previous.get(str((source/name).relative_to(root)))!=digest for name,digest in source_hashes.items()):
        raise ValueError('candidate_source_missing_without_receipt')
    rolling_sources = []
    for phase, tree in report.get('rolling_recipe', {}).get('trees', {}).items():
        if phase not in {'baseline','candidate','contract'} or tree['directory'] != phase+'-source':
            raise ValueError('invalid_rolling_source_tree')
        folder = runtime/tree['directory']
        inventory = tree['source_sha256']
        if folder.exists():
            if folder.is_symlink() or any(p.is_symlink() for p in folder.rglob('*')):
                raise ValueError('rolling_source_symlink')
            if {str(p.relative_to(folder)) for p in folder.rglob('*') if p.is_file()} != set(inventory):
                raise ValueError('unexpected_rolling_source_files')
            targets += [(folder/name,digest) for name,digest in inventory.items()]
            rolling_sources.append(folder)
        elif any(previous.get(str((folder/name).relative_to(root)))!=digest for name,digest in inventory.items()):
            raise ValueError('rolling_source_missing_without_receipt')
    verified = []
    for path,digest in targets:
        prior = previous.get(str(path.relative_to(root)))
        if prior is not None:
            if prior!=digest or path.exists() or path.is_symlink():
                raise ValueError('retired_upgrade_output_reappeared')
            continue
        info = path.lstat()
        if not path.is_relative_to(runtime) or any(p.is_symlink() for p in [path,*path.parents] if p.is_relative_to(runtime)) or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid() or sha(path) != digest:
            raise ValueError('upgrade_output_identity_changed')
        verified.append((path,digest,info.st_size,info.st_ino))
    removed = []
    for path,digest,size,inode in verified:
        if path.lstat().st_ino != inode or sha(path) != digest:
            raise ValueError('upgrade_output_changed_before_removal')
        path.unlink()
        removed.append(dict(path=str(path.relative_to(root)),sha256=digest,bytes=size))
    if source_hashes and source.exists():
        for directory in sorted([p for p in source.rglob('*') if p.is_dir()], key=lambda p:len(p.parts), reverse=True):
            directory.rmdir()
        source.rmdir()
    for folder in rolling_sources:
        for directory in sorted([p for p in folder.rglob('*') if p.is_dir()], key=lambda p:len(p.parts), reverse=True):
            directory.rmdir()
        folder.rmdir()
    return dict(status='passed', removed=removed, retained_candidate=sorted(retained),
                scope='Only current successful owned executables and exact copied candidate source. Retained inert source/evidence and all failed attempts are preserved.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--retain-candidate', action='store_true')
    args = parser.parse_args()
    path = args.report.resolve()
    if not path.is_relative_to(ROOT/'evidence/P13/upgrade-native') or path.name != 'report.json':
        raise ValueError('invalid_owned_receipt')
    report = json.loads(path.read_text())
    if not report.get('finished_at_utc'):
        raise ValueError('upgrade_still_running')
    result = retire(ROOT, report, args.retain_candidate)
    result['report'] = str(path.relative_to(ROOT))
    result['report_sha256'] = sha(path)
    result['inputs_sha256'] = {str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))}
    out = ROOT/'evidence/P13/upgrade-cleanup'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out.mkdir(parents=True)
    (out/'report.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(status=result['status'],evidence=str((out/'report.json').relative_to(ROOT)),removed_files=len(result['removed']))))


if __name__ == '__main__':
    main()
