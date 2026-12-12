#!/usr/bin/env python3
"""P15-T002 on Oracle staging: threat model and dependency supply-chain gate.

Original procedure: review vulnerability/licence/support status and authenticated/private/public trust boundaries.
Expected: mandatory unresolved critical/high issues block launch (never waived, 3 December 2026), and production images
are immutable digests with tested architecture support; no floating latest tag.

Inputs, all read-only:
  scan     - the supply-chain-scan workflow run (gh run download) on the pins staging runs: its gate, subjects and SBOMs.
  vm       - every container's image digest and platform on the staging VM (stack.running_images over the operator SSH
             path), compared with deploy/pins; and the live public capabilities.
  licences - each image SBOM's declared licences; Go modules Syft leaves unlabelled are resolved from the module's own
             licence file (`go mod download -json`, public module proxy).
  support  - each image's OS release and language runtimes against endoflife.date cycles on the run date.
  trust    - the production compose (published ports, internal networks, identity egress), with the P15-T007 receipt.

Writes report.json (checks and verdict) and security-supply-chain-dossier.json (per-image record). Exit 0 only if every
check passes. Never prints the VM address or credentials.
  python3 supply.py --scan-run RUN_ID --deploy-receipt PATH [--out DIR]
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import pins  # noqa: E402
import remote  # noqa: E402
import stack  # noqa: E402

GO = ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go'
REPO = 'parthu-reddy/MapsService'
CAPABILITIES = 'https://maps.labouffe.in/api/v1/capabilities'
REQUIRED_CAPABILITIES = ('postal', 'routing', 'search')
EOL_API = 'https://endoflife.date/api/{product}/{cycle}.json'
# Licences whose terms reach a network service's users, or that are not open source. Anything else declared in an
# image (including GPL family OS packages, which Maps runs unmodified and does not distribute) is recorded, not refused.
DENIED = re.compile(r'\b(AGPL|SSPL|BUSL|BSL-1\.1|Commons[- ]Clause|Elastic-2\.0|Confluent)\b', re.I)
# SBOM distro id -> endoflife.date product and how its cycle is named.
DISTROS = {'ubuntu': ('ubuntu', lambda v: '.'.join(v.split('.')[:2])),
           'alpine': ('alpine-linux', lambda v: '.'.join(v.split('.')[:2])),
           'debian': ('debian', lambda v: v.split('.')[0])}
ROLLING = {'wolfi'}  # rolling distributions: no release cycle; support is the application's own upstream release line
# Image subject -> (GitHub repository, release tag prefix, where its pinned version is recorded).
UPSTREAM_LINES = {'image:martin': ('maplibre/martin', 'martin-v', lambda: json.loads(
    (ROOT/'config/technology/P02-candidates.json').read_text())['images']['martin']['tag_reference'].rsplit(':', 1)[1])}
RELEASES_API = 'https://api.github.com/repos/{repo}/releases?per_page=50'
LICENCE_TEXT = [('Apache-2.0', ('apache license', 'version 2.0')), ('MPL-2.0', ('mozilla public license', '2.0')),
                ('MIT', ('permission is hereby granted, free of charge',)),
                ('BSD-3-Clause', ('redistribution and use', 'neither the name')),
                ('BSD-2-Clause', ('redistribution and use', 'this list of conditions')),
                ('ISC', ('permission to use, copy, modify, and/or distribute',)),
                ('Unlicense', ('this is free and unencumbered software',))]


class Failed(Exception):
    pass


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(argv, timeout=300, env=None, cwd=None):
    result = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, env=env, cwd=cwd)
    if result.returncode:
        raise Failed(f'{argv[0]}_{argv[1]}_failed')
    return result.stdout


def classify_licence(text):
    """SPDX id from a licence file's text, or None. BSD-3 is tried before BSD-2 (it contains BSD-2's wording)."""
    low = ' '.join(text.lower().split())
    for spdx, needles in LICENCE_TEXT:
        if all(needle in low for needle in needles):
            return spdx
    return None


def declared(package):
    return sorted({item.get('spdxExpression') or item.get('value') for item in package.get('licenses') or []} - {None, ''})


def denied(licences):
    return sorted({value for value in licences if DENIED.search(value)})


def go_licences(modules, cache):
    """module@version -> SPDX id or None, from the module's own licence file in a scratch module cache."""
    env = dict(os.environ, GOMODCACHE=str(cache), GOFLAGS='-mod=mod', GOTOOLCHAIN='local', GOPATH=str(cache.parent/'gopath'))
    found = {}
    for module in sorted(modules):
        try:
            info = json.loads(run([str(GO), 'mod', 'download', '-json', module], timeout=120, env=env, cwd=cache.parent))
        except (Failed, subprocess.TimeoutExpired, json.JSONDecodeError):
            found[module] = None
            continue
        directory = Path(info.get('Dir') or '/nonexistent')
        files = sorted(p for p in directory.glob('*') if p.is_file() and re.match(r'(?i)(licen[cs]e|copying)', p.name))
        found[module] = next((spdx for spdx in (classify_licence(p.read_text(errors='replace')) for p in files) if spdx), None)
    return found


def eol_cycle(product, cycle, fetch):
    raw = fetch(EOL_API.format(product=product, cycle=cycle))
    data = json.loads(raw)
    return dict(product=product, cycle=cycle, eol=data.get('eol'), latest=data.get('latest'), response_sha256=sha(raw))


def supported(entry, today):
    """A cycle is supported on `today` when its end of life is false or a later date."""
    eol = entry.get('eol')
    return eol is False or (isinstance(eol, str) and dt.date.fromisoformat(eol) > today)


def release_line(repo, prefix, pinned, fetch):
    """A rolling-base application is supported while its pinned version is on the newest stable major line upstream."""
    raw = fetch(RELEASES_API.format(repo=repo))
    versions = [r['tag_name'][len(prefix):] for r in json.loads(raw)
                if r['tag_name'].startswith(prefix) and not r.get('prerelease') and not r.get('draft')]
    key = lambda v: tuple(int(x) for x in re.findall(r'\d+', v)[:3])
    latest = max(versions, key=key) if versions else None
    pinned = pinned() if callable(pinned) else pinned
    return dict(component=f'{repo} {pinned}', product=repo, cycle=pinned.split('.')[0],
                eol=False if latest and key(latest)[0] == key(pinned)[0] else None, superseded=not (latest and key(latest)[0] == key(pinned)[0]), latest=latest,
                response_sha256=sha(raw))


def runtimes(artifacts):
    """(product, cycle, version) for the language runtimes an image's SBOM shows."""
    found = set()
    for package in artifacts:
        name, version = package.get('name', ''), package.get('version', '')
        if name == 'stdlib' and version.startswith('go'):
            found.add(('go', '.'.join(version[2:].split('.')[:2]), version))
        if name in ('openjdk', 'java', 'jdk', 'jre') and re.match(r'\d+', version):
            found.add(('eclipse-temurin', re.match(r'\d+', version)[0], version))
    return sorted(found)


def support_review(sbom, fetch, today, line=None):
    distro = sbom.get('distro') or {}
    rows = []
    if distro.get('id') in DISTROS:
        product, cycle = DISTROS[distro['id']]
        rows.append(dict(component=f"{distro['id']} {distro.get('versionID')}", **eol_cycle(product, cycle(distro['versionID']), fetch)))
    elif distro.get('id') in ROLLING:
        if not line:
            raise Failed(f"rolling_distro_without_upstream_line:{distro['id']}")
        rows.append(release_line(*line, fetch))
    for product, cycle, version in runtimes(sbom['artifacts']):
        rows.append(dict(component=f'{product} {version}', **eol_cycle(product, cycle, fetch)))
    for row in rows:
        row['supported'] = supported(row, today)
    return rows


def trust_boundaries(compose):
    """Per service: published ports, networks, and its exposure class; plus the boundary assertions."""
    networks, services = compose['networks'], compose['services']
    rows = {}
    for name, service in services.items():
        joined = sorted(service.get('networks') or [])
        ports = service.get('ports') or []
        exposure = ('public' if ports else 'none' if service.get('network_mode') == 'none'
                    else 'identity-egress' if 'identity_egress' in joined else 'internal')
        rows[name] = dict(networks=joined, published_ports=ports, exposure=exposure)
    checks = {
        'only_proxy_publishes_ports': sorted(n for n, r in rows.items() if r['published_ports']) == ['proxy'],
        'app_and_data_networks_internal': all(networks.get(n, {}).get('internal') is True for n in ('app', 'data')),
        'database_only_on_data': rows['database']['networks'] == ['data'],
        'only_edge_reaches_identity': sorted(n for n, r in rows.items() if 'identity_egress' in r['networks']) == ['edge'],
        'proxy_reaches_only_the_gateway': [n for n, r in rows.items() if 'ingress' in r['networks'] and n != 'proxy'] == ['gateway'],
        'data_network_members': sorted(n for n, r in rows.items() if 'data' in r['networks']) == ['database', 'edge', 'martin', 'routing', 'spatial'],
    }
    return rows, checks


def image_record(subject, findings, sbom, go_found, support):
    counts = {}
    for finding in findings:
        counts[finding['severity']] = counts.get(finding['severity'], 0) + 1
    licences, unresolved = {}, []
    for package in sbom['artifacts']:
        values = declared(package)
        if not values and package.get('type') == 'go-module':
            spdx = go_found.get(f"{package['name']}@{package['version']}")
            values = [spdx] if spdx else []
        for value in values:
            licences[value] = licences.get(value, 0) + 1
        if not values:
            unresolved.append(f"{package.get('type')}:{package['name']}@{package.get('version')}")
    return dict(reference=subject['reference'], image_sha256=subject['sha256'], architecture=subject['architecture'],
                sbom_packages=subject['packages'], findings_by_severity=counts, licences=dict(sorted(licences.items())),
                denied_licences=denied(licences), unresolved_licences=sorted(unresolved), support=support)


def fetch_url(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'maps-supply-review/1'})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--scan-run', required=True)
    parser.add_argument('--deploy-receipt', required=True, type=Path)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    started = time.monotonic()
    run_id = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    out = args.out or Path(__file__).resolve().parents[1]/'runs/P15-T002'/run_id
    out.mkdir(parents=True)
    report = dict(scenario_id='P15-T002', operation='staging_supply_chain_review', run_id=run_id, passed=False,
                  error_kind=None, checks={}, details={})
    try:
        # Scan: the workflow run's own artifacts, and that it scanned exactly the pins committed here.
        meta = json.loads(run(['gh', 'run', 'view', args.scan_run, '-R', REPO, '--json', 'conclusion,headSha,event,workflowName']))
        # The scan's SBOMs (about 50 MB) stay in a scratch directory: the workflow run keeps them and the scan report
        # kept here records their hashes.
        scratch_scan = tempfile.TemporaryDirectory(prefix='maps-supply-scan-')
        scan_dir = Path(scratch_scan.name)
        run(['gh', 'run', 'download', args.scan_run, '-R', REPO, '-D', str(scan_dir)])
        downloaded = next(scan_dir.glob('*/*/report.json'))
        scan_path = out/'scan-report.json'
        scan_path.write_bytes(downloaded.read_bytes())
        scan = json.loads(scan_path.read_text())
        artifacts = downloaded.parent
        pin_files = sorted(str(p.relative_to(ROOT)) for p in (ROOT/'deploy/pins').glob('*.env'))
        scanned_pins = {p: h for p, h in scan['inputs_sha256'].items() if p.startswith('deploy/pins/')}
        current_pins = {p: sha((ROOT/p).read_bytes()) for p in pin_files}
        gate = scan['gate']
        images = {s['id']: s for s in scan['subjects'] if s['kind'] == 'image'}
        by_subject = {}
        for finding in gate['findings']:
            by_subject.setdefault(finding['subject'], []).append(finding)
        mandatory = [f for f in gate['findings'] if f['severity'] in ('critical', 'high', 'unknown')]

        # VM: what actually runs.
        target = remote.load_target()
        found = stack.running_images(target)
        pinned = pins.compose_images()
        image_checks = stack.image_checks(found, pinned)
        loaded, _ = pins.load()
        deploy = json.loads((ROOT/args.deploy_receipt).read_text())
        capabilities = json.loads(fetch_url(CAPABILITIES))
        live = {name: bool(item.get('available')) for name, item in capabilities['features'].items()}

        # Licences and support, per image subject.
        sboms = {name: json.loads((artifacts/f"image-{name.split(':', 1)[1]}.syft.json").read_text()) for name in images}
        unlabelled = {f"{p['name']}@{p['version']}" for s in sboms.values() for p in s['artifacts']
                      if p.get('type') == 'go-module' and not declared(p) and re.match(r'v\d', p.get('version', ''))}
        with tempfile.TemporaryDirectory(prefix='maps-supply-') as scratch:
            cache = Path(scratch)/'modcache'
            cache.mkdir()
            go_found = go_licences(unlabelled, cache)
            subprocess.run([str(GO), 'clean', '-modcache'], env=dict(os.environ, GOMODCACHE=str(cache), GOTOOLCHAIN='local'),
                           capture_output=True, timeout=120)
        today = dt.datetime.now(dt.timezone.utc).date()
        dossier = {name: image_record(subject, by_subject.get(name, []), sboms[name], go_found,
                                      support_review(sboms[name], fetch_url, today, UPSTREAM_LINES.get(name))) for name, subject in images.items()}
        compose = json.loads((ROOT/'deploy/compose.production.json').read_text())
        boundaries, boundary_checks = trust_boundaries(compose)
        boundary_receipt = json.loads((ROOT/'evidence/P15/P15-T007/manifest.json').read_text())

        running_pins = {}
        for service, item in found.items():
            ref = pinned.get(item['variable'] or '')
            running_pins[service] = ref
        running_subjects = {ref for ref in running_pins.values() if ref}
        subject_refs = {s['reference'] for s in images.values()}
        checks = {
            'pre:scan_is_the_pins_running_here': meta['conclusion'] == 'success' and meta['workflowName'] == 'supply-chain-scan'
                                                 and scanned_pins == current_pins,
            'pre:every_running_image_has_an_sbom': bool(running_subjects) and running_subjects <= subject_refs
                                                   and all(images[s]['packages'] > 0 for s in images
                                                           if images[s]['reference'] in running_subjects),
            'pre:data_flow_inventory_exists': set(boundaries) == set(compose['services'])
                                              and (ROOT/'docs/implementation-plan/FLOW-DIAGRAMS.json').is_file(),
            'step:findings_recorded_per_image': set(dossier) == set(images) and all(r['sbom_packages'] > 0 for r in dossier.values()),
            'step:no_denied_licence': all(not r['denied_licences'] for r in dossier.values()),
            'step:every_image_has_supported_components': all(r['support'] and all(s['supported'] for s in r['support'])
                                                             for r in dossier.values()),
            'step:trust_boundaries_hold': all(boundary_checks.values()) and boundary_receipt.get('status') == 'passed',
            'expected:no_mandatory_finding': gate['launch_eligible'] is True and not gate['reasons'] and not mandatory,
            'expected:running_images_are_pinned_digests_on_arm64': bool(image_checks) and all(image_checks.values())
                                                                   and all(item['platform'] == 'linux/arm64' for item in found.values()),
            'expected:no_floating_tag': all(p['tag'] != 'latest' and pins.DIGEST.fullmatch(p['digest']) for p in loaded.values())
                                        and all(re.search(r'@sha256:[0-9a-f]{64}$', r) for r in subject_refs),
            'expected:deployed_stack_verified': deploy.get('passed') is True and bool(deploy.get('checks'))
                                                and all(v is True for v in deploy['checks'].values())
                                                and deploy.get('pins_sha256') == stack.pins_digest(),
            'expected:architecture_serves_live_capabilities': all(live.get(name) is True for name in REQUIRED_CAPABILITIES),
        }
        report['checks'] = checks
        report['details'] = dict(
            scan=dict(run=args.scan_run, head_sha=meta['headSha'], event=meta['event'], launch_eligible=gate['launch_eligible'],
                      reasons=gate['reasons'], report_sha256=sha(scan_path.read_bytes()), not_scanned=scan.get('not_scanned')),
            running={s: dict(platform=i['platform'], pinned=running_pins[s], matches=image_checks.get(f'image:{s}'))
                     for s, i in sorted(found.items())},
            deploy_receipt=str(args.deploy_receipt), capabilities=live, trust_boundary_checks=boundary_checks,
            go_licences_resolved=sum(1 for v in go_found.values() if v), go_licences_unresolved=sorted(k for k, v in go_found.items() if not v),
            today=today.isoformat())
        (out/'security-supply-chain-dossier.json').write_text(json.dumps(dict(
            scenario_id='P15-T002', run_id=run_id, images=dossier, trust_boundaries=boundaries,
            trust_boundary_classes=dict(public='proxy (Cloudflare-fronted HTTPS); anonymous public map routes through the gateway',
                                        authenticated='edge: labouffe identity over mutual TLS (identity_egress); private reads '
                                                      'need a labouffe principal (P15-T007 receipt)',
                                        private='app and data are internal networks; database only on data',
                                        java=dict(gateway=dossier.get('image:gateway', {}).get('reference'),
                                                  identity_service='labouffe-owned, outside Maps images; reached only by edge')),
            exceptions=[]), indent=2) + '\n')
        report['passed'] = all(checks.values())
        scratch_scan.cleanup()
    except (Failed, OSError, ValueError, KeyError, StopIteration, subprocess.TimeoutExpired, remote.RemoteError) as failure:
        report['error_kind'] = type(failure).__name__ + (f':{failure}' if isinstance(failure, Failed) else '')
    report['elapsed_seconds'] = round(time.monotonic() - started, 1)
    (out/'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'run_id': run_id, 'passed': report['passed'], 'error_kind': report['error_kind'],
                      'failed': sorted(k for k, v in report['checks'].items() if not v)}))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
