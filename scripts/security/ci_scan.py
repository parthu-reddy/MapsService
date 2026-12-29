#!/usr/bin/env python3
"""Maps dependency and image vulnerability gate for CI (.github/workflows/supply-chain.yml).

Scans, with checksum-pinned Syft and Grype (config/toolchain/security-scanners.json) and a freshly validated Grype
database, every image deploy/pins names (the Maps builds and the mirrored third-party images the Oracle server runs),
the pinned third-party images that are not mirrored (supply_chain.image_subjects), and the Go, npm and Python lock
files. The decision is supply_chain.evaluate, unchanged: missing coverage, an unverified image identity or platform,
an empty SBOM, a failed tool, unknown severity and any critical/high finding all fail. Images are read from their
registries by digest (no Docker daemon, no container run). Registry credentials come from the Docker config that
docker/login-action writes; nothing here reads or logs them.

    python3 scripts/security/ci_scan.py --tools DIR --output evidence/ci-security/UNIQUE [--select ID ...]

Exit 0 only when the whole inventory was scanned and the gate is eligible. --select scans a subset for a bounded check
and can never pass: the gate records partial_selection.
"""
from pathlib import Path
import argparse
import concurrent.futures
import datetime as dt
import hashlib
import json
import os
import platform
import re
import secrets
import subprocess
import sys
import tarfile
import threading
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/dev'))
sys.path.insert(0, str(ROOT/'scripts/deploy'))
sys.path.insert(0, str(ROOT/'scripts/security'))
from owned_process import run, install_cancellation  # noqa: E402
import pins  # noqa: E402
import supply_chain  # noqa: E402

CONFIG = ROOT/'config/toolchain/security-scanners.json'
DIGEST = re.compile(r'@(sha256:[0-9a-f]{64})')
ARCHIVE_LIMIT = 256 << 20
SCAN_WORKERS = 4  # the ubuntu-24.04-arm runner's vCPUs
# Lock files, staged under the names Syft's catalogers recognise. ids match supply_chain.py's subjects where they overlap.
SOURCES = {
    'source:go-modules': {'go.mod': 'go.mod', 'go.sum': 'go.sum'},
    'npm:web': {'package.json': 'apps/web/package.json', 'package-lock.json': 'apps/web/package-lock.json'},
    'npm:api-types': {'package.json': 'tools/api-types/package.json', 'package-lock.json': 'tools/api-types/package-lock.json'},
    'npm:browser-tests': {'package.json': 'tests/e2e/package.json', 'package-lock.json': 'tests/e2e/package-lock.json'},
    'npm:technology': {'package.json': 'experiments/P02/package.json', 'package-lock.json': 'experiments/P02/package-lock.json'},
    'pypi:tools': {'requirements.txt': 'experiments/P02/requirements-tools-darwin-arm64.lock'},
    'pypi:oracle': {'requirements.txt': 'experiments/P02/topology/requirements-oracle.lock'},
}


def sha(path):
    return supply_chain.sha(path)


def host_platform():
    machine = {'aarch64': 'arm64', 'arm64': 'arm64', 'x86_64': 'amd64'}.get(platform.machine().lower(), platform.machine())
    return f'{platform.system().lower()}_{machine}'


def ensure_tool(name, config, dest, fetch=None):
    """Download (or reuse) the pinned release archive, verify archive and binary checksums, return (binary, receipt)."""
    spec = config['tools'][name]
    plat = host_platform()
    if plat not in spec['platforms']:
        raise ValueError(f'{name}_platform_unpinned:{plat}')
    pin = spec['platforms'][plat]
    url = spec['url'].format(version=spec['version'], platform=plat)
    dest.mkdir(parents=True, exist_ok=True)
    archive = dest/url.rsplit('/', 1)[1]
    reused = archive.is_file() and sha(archive) == pin['archive_sha256']
    if not reused:
        part = archive.with_name(archive.name+'.part')
        data = (fetch or download)(url)
        if hashlib.sha256(data).hexdigest() != pin['archive_sha256']:
            raise ValueError(f'{name}_archive_checksum_mismatch')
        part.write_bytes(data)
        part.replace(archive)
    with tarfile.open(archive) as bundle:
        member = bundle.getmember(name)
        if not member.isfile():
            raise ValueError(f'{name}_archive_member_invalid')
        binary = bundle.extractfile(member).read()
    if hashlib.sha256(binary).hexdigest() != pin['binary_sha256']:
        raise ValueError(f'{name}_binary_checksum_mismatch')
    path = dest/name/spec['version']/name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(binary)
    path.chmod(0o755)
    return path, dict(version=spec['version'], platform=plat, url=url, archive_sha256=pin['archive_sha256'],
                      binary_sha256=pin['binary_sha256'], archive_reused=reused)


def download(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'MapsService-ci-scan'})
    with urllib.request.urlopen(request, timeout=120) as response:
        data = response.read(ARCHIVE_LIMIT+1)
    if len(data) > ARCHIVE_LIMIT:
        raise ValueError('scanner_archive_limit')
    return data


def image_inventory(pins_dir, upstream, base):
    """(subjects to scan, upstream images not scanned and why). A missing or malformed pin stays a subject: it must block."""
    rows, covered, mirrored, published = [], [], set(), {}
    for name in pins.IMAGES:
        path = pins_dir/f'{name}.env'
        row = dict(id='image:'+name, origin='published pin deploy/pins/'+path.name)
        if not path.is_file():
            rows.append({**row, 'reference': None, 'error': 'pin_missing'})
            continue
        try:
            pin = pins.parse(name, path.read_text())
        except pins.PinError:
            rows.append({**row, 'reference': None, 'error': 'pin_malformed'})
            continue
        rows.append({**row, 'reference': pins.reference(name, pin, base)})
        published[pins.reference(name, pin, base)] = name
        mirrored.update(DIGEST.findall(pin['source']))
    for name, reference in upstream.items():
        found = DIGEST.findall(reference)
        if reference in published:
            covered.append(dict(id='upstream:'+name, reference=reference, reason=f'the published pin image:{published[reference]}, scanned there'))
        elif found and found[-1] in mirrored:
            covered.append(dict(id='upstream:'+name, reference=reference, reason='mirrored by a deploy/pins image, scanned there'))
        else:
            rows.append(dict(id='upstream:'+name, origin='pinned third-party', reference=reference))
    return rows, covered


def image_identity(reference, metadata, expected_platform):
    """Subject identity from Syft's registry metadata: the pinned digest must be what was read, on the deploy platform."""
    digest = reference.rsplit('@', 1)[-1]
    seen = {metadata.get('manifestDigest')} | {value.rsplit('@', 1)[-1] for value in metadata.get('repoDigests') or []}
    observed = f"{metadata.get('os')}/{metadata.get('architecture')}"
    verified = digest in seen and observed == expected_platform
    return dict(sha256=metadata.get('imageID') if verified else None,
                architecture=metadata.get('architecture') if verified else None, observed_platform=observed)


def sbom_counts(document):
    artifacts = document.get('artifacts') or []
    return dict(packages=len(artifacts), licences_unknown=sum(not item.get('licenses') for item in artifacts))


def decide(subjects, scans, selection):
    gate = supply_chain.evaluate(subjects, scans)
    if selection:
        gate['reasons'] = sorted(set(gate['reasons']) | {'partial_selection'})
        gate['launch_eligible'] = False
    gate['scope'] = 'CI known-vulnerability and immutable-image gate (supply_chain.evaluate). ' + gate['scope']
    return gate


def main(argv=None):
    install_cancellation()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--tools', type=Path, required=True, help='scanner archives, binaries and the Grype database')
    parser.add_argument('--output', type=Path, required=True, help='new directory under evidence/')
    parser.add_argument('--select', action='append', default=[], help='scan only this subject id; never passes')
    args = parser.parse_args(argv)
    out = args.output.resolve()
    out.relative_to(ROOT/'evidence')
    out.mkdir(parents=True, exist_ok=False)
    tools_dir = args.tools.resolve()
    started = time.monotonic()
    run_id = secrets.token_hex(16)
    report = dict(status='running', errors=[], run_id=run_id, started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                  selection=sorted(args.select), commands=[], subjects=[], scans=[], not_scanned=[], inputs_sha256={},
                  production_ready=False)

    lock = threading.Lock()  # scans run in worker threads; the report, its file and the event log are shared

    def save():
        with lock:
            (out/'report.json').write_text(json.dumps(report, indent=2)+'\n')

    def event(stage, cause='none', elapsed=0.0):
        row = dict(operation='ci_supply_chain_scan', stage=stage, run_id=run_id, elapsed_seconds=round(elapsed, 3), error_kind=cause)
        with lock:
            with (out/'events.jsonl').open('a') as stream:
                stream.write(json.dumps(row)+'\n')
            print(json.dumps(row), flush=True)

    def call(stage, command, env, timeout):
        tick = time.monotonic()
        event(stage)
        try:
            result = run(list(map(str, command)), cwd=ROOT, env=env, timeout=timeout, grace=10)
            code, stdout, stderr = result.returncode, result.stdout, result.stderr
        except subprocess.TimeoutExpired as error:
            code, stdout, stderr = 124, error.stdout or '', error.stderr or ''
            stdout = stdout.decode(errors='replace') if isinstance(stdout, bytes) else stdout
            stderr = stderr.decode(errors='replace') if isinstance(stderr, bytes) else stderr
        (out/(stage+'.stdout')).write_text(stdout)
        (out/(stage+'.stderr')).write_text(stderr)
        elapsed = time.monotonic()-tick
        with lock:
            report['commands'].append(dict(stage=stage, argv=list(map(str, command)), exit_code=code, elapsed_seconds=round(elapsed, 3)))
        event(stage, 'none' if code == 0 else 'deadline_exceeded' if code == 124 else 'scanner_failed', elapsed)
        save()
        return stdout, code

    def observe(relative):
        report['inputs_sha256'][relative] = sha(ROOT/relative)

    try:
        config = json.loads(CONFIG.read_text())
        for relative in ['config/toolchain/security-scanners.json', 'config/toolchain/stack-images.json',
                         'config/technology/P02-candidates.json', 'config/deploy/oracle-staging.json',
                         'scripts/security/ci_scan.py', 'scripts/security/supply_chain.py', 'scripts/deploy/pins.py',
                         *sorted(str(p.relative_to(ROOT)) for p in (ROOT/'deploy/pins').glob('*.env')),
                         *sorted({source for files in SOURCES.values() for source in files.values()})]:
            observe(relative)
        report['scanners'] = {}
        binaries = {}
        for name in ['syft', 'grype']:
            tick = time.monotonic()
            event(name+'-install')
            binaries[name], report['scanners'][name] = ensure_tool(name, config, tools_dir)
            event(name+'-install', elapsed=time.monotonic()-tick)
        report['platform'] = config['platform']
        env = dict(os.environ, SYFT_CHECK_FOR_APP_UPDATE='false', SYFT_JAVASCRIPT_INCLUDE_DEV_DEPENDENCIES='true',
                   GRYPE_CHECK_FOR_APP_UPDATE='false', GRYPE_DB_CACHE_DIR=str(tools_dir/'grype-db'),
                   GRYPE_DB_VALIDATE_AGE='true', GRYPE_DB_MAX_ALLOWED_BUILT_AGE=config['grype_db_max_age'],
                   GRYPE_DB_AUTO_UPDATE='false')
        _, update_code = call('grype-db-update', [binaries['grype'], 'db', 'update'], env, 900)
        raw, status_code = call('grype-db-status', [binaries['grype'], 'db', 'status', '-o', 'json'], env, 120)
        try:
            report['database'] = {k: v for k, v in json.loads(raw).items() if k != 'path'}
        except ValueError:
            report['database'] = dict(valid=False, error='status_unreadable')
        database_ready = update_code == 0 and status_code == 0 and report['database'].get('valid') is True

        images, report['not_scanned'] = image_inventory(ROOT/'deploy/pins', supply_chain.image_subjects(), pins.registry())
        work = [dict(id=key, kind='npm' if key.startswith('npm:') else 'source', files=files) for key, files in SOURCES.items()]
        work += [dict(kind='image', **row) for row in images]
        unknown = set(args.select) - {row['id'] for row in work}
        if unknown:
            raise ValueError('unknown_selection:'+','.join(sorted(unknown)))
        def scan(item):
            """One subject → (subject, scan record). Runs in a worker thread; only call() touches the shared report."""
            slug = re.sub(r'[^A-Za-z0-9_.-]', '-', item['id'])
            sbom = out/(slug+'.syft.json')
            if item['kind'] == 'image':
                subject = dict(id=item['id'], kind='image', reference=item['reference'] or '', origin=item['origin'])
                if not item['reference']:
                    return subject, dict(subject=item['id'], status='unavailable', reason=item['error'])
                _, code = call(slug+'-sbom', [binaries['syft'], 'scan', 'registry:'+item['reference'], '--platform', config['platform'],
                                              '-o', f'syft-json={sbom}'], env, 1200)
            else:
                stage = tools_dir/'sources'/slug
                stage.mkdir(parents=True, exist_ok=True)
                digests = []
                for target, source in sorted(item['files'].items()):
                    (stage/target).write_bytes((ROOT/source).read_bytes())
                    digests.append(f'{source}:{sha(ROOT/source)}')
                subject = dict(id=item['id'], kind=item['kind'], paths=sorted(item['files'].values()),
                               sha256=hashlib.sha256('\n'.join(digests).encode()).hexdigest())
                _, code = call(slug+'-sbom', [binaries['syft'], 'scan', 'dir:'+str(stage), '-o', f'syft-json={sbom}'], env, 300)
            if code or not sbom.is_file():
                return subject, dict(subject=item['id'], status='unavailable', reason='sbom_failed')
            document = json.loads(sbom.read_text())
            subject.update(sbom_counts(document))
            if item['kind'] == 'image':
                subject.update(image_identity(item['reference'], document['source']['metadata'], config['platform']))
            if not database_ready:
                return subject, dict(subject=item['id'], status='unavailable', reason='validated_vulnerability_database_unavailable')
            raw, code = call(slug+'-cves', [binaries['grype'], 'sbom:'+str(sbom), '-o', 'json'], env, 600)
            try:
                vulnerabilities = supply_chain.grype_vulnerabilities(json.loads(raw))
                return subject, dict(subject=item['id'], subject_sha256=subject.get('sha256'), status='complete' if not code else 'unavailable',
                                     vulnerabilities=vulnerabilities, evidence_sha256=sha(out/(slug+'-cves.stdout')))
            except (ValueError, KeyError, TypeError, AttributeError):
                return subject, dict(subject=item['id'], status='unavailable', reason='scanner_output_unreadable')

        # Pulling an image from OCIR dominates each scan (run 49202142561: 15 serial image SBOMs, about 200 s), so
        # subjects are scanned SCAN_WORKERS at a time; the report keeps the inventory's order whatever finishes first.
        selected = [item for item in work if not args.select or item['id'] in args.select]
        with concurrent.futures.ThreadPoolExecutor(max_workers=SCAN_WORKERS) as pool:
            for subject, record in pool.map(scan, selected):
                report['subjects'].append(subject)
                report['scans'].append(record)
        save()
        report['gate'] = decide(report['subjects'], report['scans'], args.select)
        if any(sha(ROOT/name) != want for name, want in report['inputs_sha256'].items()):
            raise ValueError('source_changed_during_scan')
        report['status'] = 'passed'
    except Exception as error:  # the first failure is kept by class or our own finite ValueError text, never raw output
        report['errors'].append(str(error) if isinstance(error, ValueError) else type(error).__name__)
        report['status'] = 'failed'
    finally:
        report['finished_at_utc'] = dt.datetime.now(dt.timezone.utc).isoformat()
        report['elapsed_seconds'] = round(time.monotonic()-started, 3)
        gate = report.get('gate', {})
        report['summary'] = dict(subjects=len(report['subjects']), complete_scans=sum(s.get('status') == 'complete' for s in report['scans']),
                                 findings_by_severity={level: sum(f['severity'] == level for f in gate.get('findings', []))
                                                       for level in sorted({f['severity'] for f in gate.get('findings', [])})})
        event('complete', 'none' if not report['errors'] else 'review_incomplete', time.monotonic()-started)
        report['artifacts_sha256'] = {str(p.relative_to(out)): sha(p) for p in sorted(out.rglob('*')) if p.is_file() and p.name != 'report.json'}
        save()
        # The log of a run is public: it says whether the gate passed, never what was found. The findings are in report.json.
        print(json.dumps(dict(status=report['status'], report=str(out/'report.json'), errors=report['errors'],
                              launch_eligible=gate.get('launch_eligible', False), subjects=report['summary']['subjects'],
                              complete_scans=report['summary']['complete_scans'])), flush=True)
    return 0 if report['status'] == 'passed' and report['gate']['launch_eligible'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
