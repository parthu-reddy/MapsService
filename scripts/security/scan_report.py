#!/usr/bin/env python3
"""Seal the image scan's report for its one reader, and open a sealed one.

The repository is public, so anyone signed in to GitHub can download what a workflow uploads. The scan therefore uploads
only a file encrypted (CMS, AES-256-GCM, RSA-OAEP) to config/security/scan-report.crt. The key is on the operator's Mac.

    python3 scripts/security/scan_report.py seal DIR --output FILE    # the workflow: DIR must hold a report
    python3 scripts/security/scan_report.py open RUN_ID               # the Mac: download, open into evidence/ (ignored by Git)
    python3 scripts/security/scan_report.py keygen                    # the Mac, once; a new key does not open old reports
"""
from pathlib import Path
import argparse
import io
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[2]
CERTIFICATE = ROOT/'config/security/scan-report.crt'
KEY = Path.home()/'.config/maps-scan-report/key.pem'
OPENED = ROOT/'evidence/ci-security'
NAME = 'report.cms'


def openssl():
    """An OpenSSL of version 3 or later. The one macOS ships is LibreSSL, which cannot write this format."""
    for found in (shutil.which('openssl'), '/opt/homebrew/opt/openssl@3/bin/openssl', '/usr/local/opt/openssl@3/bin/openssl'):
        if found and Path(found).is_file():
            words = subprocess.run([found, 'version'], capture_output=True, text=True).stdout.split()
            if words[:1] == ['OpenSSL'] and int(words[1].split('.')[0]) >= 3:
                return found
    raise SystemExit('OpenSSL 3 is needed (macOS: Homebrew openssl@3)')


def cms(*arguments, data):
    done = subprocess.run([openssl(), 'cms', *map(str, arguments)], input=data, capture_output=True)
    if done.returncode or not done.stdout:
        raise SystemExit('the report could not be processed by openssl cms')
    return done.stdout


def seal(folder, output, certificate=CERTIFICATE):
    if not any(folder.rglob('report.json')):
        raise SystemExit('no report.json to seal')
    packed = io.BytesIO()
    with tarfile.open(fileobj=packed, mode='w:gz') as archive:
        archive.add(folder, arcname='.')
    sealed = cms('-encrypt', '-binary', '-aes-256-gcm', '-outform', 'DER', '-recip', certificate,
                 '-keyopt', 'rsa_padding_mode:oaep', '-keyopt', 'rsa_oaep_md:sha256', data=packed.getvalue())
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(sealed)


def unseal(sealed, folder, key=KEY):
    """Nothing is written unless the whole file is authentic: openssl's answer is used only when it ended well."""
    packed = cms('-decrypt', '-binary', '-inform', 'DER', '-inkey', key, data=sealed)
    folder.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(packed), mode='r:gz') as archive:
        archive.extractall(folder, filter='data')


def fetch(run_id):
    with tempfile.TemporaryDirectory() as raw:
        subprocess.run(['gh', 'run', 'download', str(run_id), '--dir', raw], cwd=ROOT, check=True)
        found = list(Path(raw).rglob(NAME))
        if len(found) != 1:
            raise SystemExit(f'run {run_id} has {len(found)} sealed reports, not one')
        return found[0].read_bytes()


def keygen(key=KEY, certificate=CERTIFICATE):
    if key.exists():
        raise SystemExit(f'{key} exists; it opens the reports sealed so far')
    key.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    certificate.parent.mkdir(parents=True, exist_ok=True)
    # openssl creates a private key readable by its owner only, whatever the umask is.
    subprocess.run([openssl(), 'req', '-x509', '-newkey', 'rsa:4096', '-nodes', '-keyout', str(key), '-out', str(certificate),
                    '-days', '3650', '-subj', '/CN=maps scan report'], check=True, capture_output=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='command', required=True)
    sealing = commands.add_parser('seal')
    sealing.add_argument('folder', type=Path)
    sealing.add_argument('--output', type=Path, required=True)
    commands.add_parser('open').add_argument('run_id', type=int)
    commands.add_parser('keygen')
    args = parser.parse_args(argv)
    if args.command == 'keygen':
        keygen()
    elif args.command == 'seal':
        seal(args.folder, args.output)
    else:
        folder = OPENED/f'opened-{args.run_id}'
        if not folder.exists():
            unseal(fetch(args.run_id), folder)
        for path in sorted(folder.rglob('report.json')):
            report = json.loads(path.read_text())
            print(json.dumps(dict(report=str(path.relative_to(ROOT)), status=report['status'], errors=report['errors'],
                                  summary=report.get('summary'), reasons=report.get('gate', {}).get('reasons', [])), indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
