#!/usr/bin/env python3
"""Install the selected official Go archive inside .tools, without system changes."""
from pathlib import Path, PurePosixPath
import argparse
import datetime
import hashlib
import json
import os
import platform
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[2]


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify_archive(path, spec):
    if path.stat().st_size != spec['size'] or digest(path) != spec['sha256']:
        raise ValueError('Go archive size/SHA-256 differs from the pinned official metadata')
    with tarfile.open(path, 'r:gz') as archive:
        for item in archive:
            parts = PurePosixPath(item.name).parts
            if not parts or parts[0] != 'go' or '..' in parts or item.name.startswith('/'):
                raise ValueError('Archive member outside go/')
            if not (item.isfile() or item.isdir()):
                raise ValueError('Links/devices are not accepted in the SDK archive')


def install(root, candidates, system, arch):
    selected = candidates['go']
    spec = selected['archives'][system + '/' + arch]
    version = selected['version']
    if not version.startswith('go1.') or '/' in version:
        raise ValueError('Invalid selected Go version')
    parent = root / '.tools' / 'go'
    parent.mkdir(parents=True, exist_ok=True)
    target = parent / (version + '-' + system + '-' + arch)
    stamp_path = target / 'installation.json'
    if target.exists():
        stamp = json.loads(stamp_path.read_text())
        if stamp['archive_sha256'] != spec['sha256'] or digest(target/'go/bin/go') != stamp['go_binary_sha256']:
            raise ValueError('Existing SDK differs from its installation record; preserved without overwriting')
        return target, stamp, False
    archives = root / '.tools' / 'downloads'
    archives.mkdir(parents=True, exist_ok=True)
    download = archives / spec['filename']
    if not download.exists():
        request = urllib.request.Request('https://go.dev/dl/' + spec['filename'],
                                         headers={'User-Agent': 'MapsService-P02-toolchain'})
        temporary = archives / (spec['filename'] + '.' + os.urandom(6).hex() + '.part')
        size = 0
        with urllib.request.urlopen(request, timeout=30) as response, temporary.open('xb') as output:
            if not response.url.startswith('https://'):
                raise ValueError('Download redirected away from HTTPS')
            while block := response.read(1024*1024):
                size += len(block)
                if size > spec['size']:
                    raise ValueError('Download exceeds selected archive size')
                output.write(block)
        verify_archive(temporary, spec)
        os.link(temporary, download)
        temporary.unlink()
    verify_archive(download, spec)
    stage = Path(tempfile.mkdtemp(prefix='install-', dir=parent))
    try:
        with tarfile.open(download, 'r:gz') as archive:
            archive.extractall(stage, filter='data')
        executable = stage / 'go/bin/go'
        env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off')
        result = subprocess.run([str(executable), 'version'], env=env,
                                capture_output=True, text=True, timeout=20, check=True)
        if result.stdout.strip() != f'go version {version} {system}/{arch}':
            raise ValueError('Installed compiler version/platform differs from candidate')
        stamp = {'installed_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                 'version': version, 'platform': system+'/'+arch,
                 'archive_sha256': spec['sha256'], 'archive_size': spec['size'],
                 'go_binary_sha256': digest(executable), 'command': result.args,
                 'actual': result.stdout.strip(), 'system_paths_modified': False}
        (stage/'installation.json').write_text(json.dumps(stamp, indent=2)+'\n')
        stage.rename(target)
        return target, stamp, True
    except BaseException:
        # Retain failed installation inputs and partial directory for diagnosis.
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output')
    args = parser.parse_args()
    system = {'Darwin':'darwin', 'Linux':'linux'}.get(platform.system())
    arch = {'arm64':'arm64', 'aarch64':'arm64', 'x86_64':'amd64'}.get(platform.machine())
    candidates = json.loads((ROOT/'config/technology/P02-candidates.json').read_text())
    target, stamp, created = install(ROOT, candidates, system, arch)
    report = {'created':created, 'sdk_path':str(target/'go'), 'installation':stamp,
              'scope':'Local compiler only; no application/engine acceptance.'}
    if args.output:
        output = ROOT / args.output
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open('x') as stream:
            stream.write(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
