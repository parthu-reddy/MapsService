#!/usr/bin/env python3
"""Move named files or folders off the SSD onto the registered external drive.

Each path is copied to `/Volumes/Parthu/Offload/<original absolute path>`, every
copied file is re-read from the drive and its SHA-256 compared with the source,
symlinks inside a folder are recreated with the same target, and only then is the
source removed. A manifest per run (paths, sizes, hashes)
goes to `/Volumes/Parthu/Offload/_manifests/<stamp>.json` and to --receipt.

Without --apply it only reports what would move. Nothing is moved when the drive
is not the registered volume, when a destination already exists, when a source
is a symlink, or when a file is open by a process (lsof). To bring something
back, copy it from the Offload tree to its original path.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clone_retire  # noqa: E402  (shares the volume identity check and read-only-safe delete)

ROOT = Path(clone_retire.VOLUME) / 'Offload'


def digest(path):
    h = hashlib.sha256()
    with open(path, 'rb') as stream:
        for block in iter(lambda: stream.read(1 << 22), b''):
            h.update(block)
    return h.hexdigest()


def files_of(src):
    if src.is_file():
        return [src]
    return sorted(p for p in src.rglob('*') if p.is_file() and not p.is_symlink())


def links_of(src):
    return sorted(p for p in src.rglob('*') if p.is_symlink()) if src.is_dir() else []


def open_files(src):
    proc = subprocess.run(['lsof', '-Fn', '+D' if src.is_dir() else '--', str(src)],
                          capture_output=True, text=True, timeout=120)
    return [l[1:] for l in proc.stdout.splitlines() if l.startswith('n')]


def offload(src, root):
    src = src.resolve(strict=True)
    if src.is_symlink():
        raise SystemExit(f'refusing symlink: {src}')
    dest = root / src.relative_to('/')
    if dest.exists():
        raise SystemExit(f'destination exists: {dest}')
    held = open_files(src)
    if held:
        raise SystemExit(f'open by a process: {held[:3]}')
    rows = []
    for f in files_of(src):
        target = dest / f.relative_to(src) if src.is_dir() else dest
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, target)
        expected = digest(f)
        if digest(target) != expected:
            raise SystemExit(f'copy mismatch: {f}')
        rows.append({'path': str(f), 'bytes': f.stat().st_size, 'sha256': expected})
    links = []
    for link in links_of(src):
        target = dest / link.relative_to(src)
        target.parent.mkdir(parents=True, exist_ok=True)
        os.symlink(os.readlink(link), target)
        if os.readlink(target) != os.readlink(link):
            raise SystemExit(f'link mismatch: {link}')
        links.append({'path': str(link), 'target': os.readlink(link)})
    if src.is_dir():
        clone_retire.remove_tree(src)
    else:
        src.unlink()
    return {'source': str(src), 'destination': str(dest), 'files': len(rows),
            'bytes': sum(r['bytes'] for r in rows), 'rows': rows, 'links': links}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('paths', nargs='+', type=Path)
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--receipt', type=Path)
    args = ap.parse_args(argv)
    if not clone_retire.volume_ok():
        raise SystemExit('registered archive volume is not mounted and writable')
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    report = {'stamp': stamp, 'apply': args.apply, 'moved': []}
    try:
        for p in args.paths:
            if not args.apply:
                fs = files_of(p.resolve(strict=True))
                print(f'would move {p} ({len(fs)} files, {sum(f.stat().st_size for f in fs)} bytes)')
                continue
            report['moved'].append(offload(p, ROOT))
            print(f"moved {p} -> {report['moved'][-1]['destination']}")
    finally:
        if args.apply:
            (ROOT / '_manifests').mkdir(parents=True, exist_ok=True)
            text = json.dumps(report, indent=2) + '\n'
            (ROOT / '_manifests' / f'{stamp}.json').write_text(text)
            if args.receipt:
                args.receipt.parent.mkdir(parents=True, exist_ok=True)
                args.receipt.write_text(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
