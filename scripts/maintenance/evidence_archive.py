#!/usr/bin/env python3
"""Verified cold evidence/build archiving; explicit restore, no active runtime moves."""
from pathlib import Path
import argparse
import base64
import ctypes
import fcntl
import hashlib
import json
import os
import plistlib
import shutil
import sqlite3
import stat
import subprocess
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[2]
COLD_BUILD_ROOTS = {'P%02d' % n for n in range(1, 14)} | {
    'dev', 'mapexperience', 'directions-browser', 'mapassets',
    'independentmaps', 'national', 'security',
}
sys.path.insert(0, str(Path(__file__).resolve().parent))
import reclaim_builds


def attributes(path):
    if sys.platform != 'darwin':
        return {k: base64.b64encode(os.getxattr(path, k, follow_symlinks=False)).decode() for k in os.listxattr(path, follow_symlinks=False)}
    values = {os.fsdecode(k): base64.b64encode(v).decode() for k, v in reclaim_builds.xattrs(path).items()}
    acl = reclaim_builds.acl(path)
    if acl:
        values['_maps_archive_acl'] = base64.b64encode(acl).decode()
    return values


def restore_attributes(path, values):
    if sys.platform != 'darwin':
        for key, value in values.items():
            os.setxattr(path, key, base64.b64decode(value), follow_symlinks=False)
        return
    lib = reclaim_builds.libc()
    lib.setxattr.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32, ctypes.c_int]
    lib.setxattr.restype = ctypes.c_int
    for key, encoded in values.items():
        raw = base64.b64decode(encoded)
        if key == '_maps_archive_acl':
            lib.acl_from_text.argtypes = [ctypes.c_char_p]
            lib.acl_from_text.restype = ctypes.c_void_p
            lib.acl_set_file.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p]
            lib.acl_set_file.restype = ctypes.c_int
            acl = lib.acl_from_text(raw)
            if not acl:
                raise ValueError('restore_acl_unavailable')
            try:
                if lib.acl_set_file(os.fsencode(path), 0x100, acl):
                    raise ValueError('restore_acl_failed')
            finally:
                lib.acl_free(acl)
        elif lib.setxattr(os.fsencode(path), os.fsencode(key), raw, len(raw), 0, 1):
            raise ValueError('restore_xattr_failed')


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def fingerprint(path):
    s = Path(path).lstat()
    return [s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns]


def relative(name):
    p = Path(name)
    allowed = (len(p.parts) >= 2 and p.parts[0] == 'evidence') or (
        len(p.parts) >= 3 and p.parts[0] == '.tools' and p.parts[1] in COLD_BUILD_ROOTS)
    if not isinstance(name, str) or p.is_absolute() or '..' in p.parts or not allowed:
        raise ValueError('invalid_evidence_path')
    return p


def confined(base, name):
    p = base / name
    if p.resolve() != p.absolute() or not p.resolve().is_relative_to(base.resolve()):
        raise ValueError('symlink_or_escaped_path')
    return p


class Catalogue:
    def close(self):
        db = getattr(self, 'db', None)
        if db is not None:
            db.close()
            self.db = None

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass

    def __init__(self, root, storage=None, create=False):
        self.root = Path(root).resolve()
        self.index = self.root / '.tools/evidence-archive/index.sqlite'
        if self.index.resolve() != self.index.absolute():
            raise ValueError('symlink_archive_index')
        self.verified = {}
        if create:
            self.index.parent.mkdir(parents=True, exist_ok=True)
            storage = Path(storage).absolute()
            if storage.resolve() != storage or storage.is_relative_to(self.root):
                raise ValueError('invalid_archive_root')
            storage.mkdir(parents=True, exist_ok=True)
            marker = storage / 'ARCHIVE-IDENTITY.json'
            if not marker.exists():
                if any(storage.iterdir()):
                    raise ValueError('nonempty_unregistered_archive')
                with marker.open('x') as stream:
                    json.dump({'identity': uuid.uuid4().hex, 'project': str(self.root)}, stream)
                    stream.flush()
                    os.fsync(stream.fileno())
            identity = json.loads(marker.read_text())
            if identity.get('project') != str(self.root):
                raise ValueError('archive_project_mismatch')
            db = sqlite3.connect(self.index)
            db.execute('PRAGMA synchronous=FULL')
            db.execute('CREATE TABLE IF NOT EXISTS metadata(key TEXT PRIMARY KEY,value TEXT)')
            db.execute('CREATE TABLE IF NOT EXISTS files(path TEXT PRIMARY KEY,sha256 TEXT,size INTEGER,mode INTEGER,mtime INTEGER,atime INTEGER,flags INTEGER,xattrs TEXT)')
            existing = dict(db.execute('SELECT key,value FROM metadata'))
            desired = {'storage': str(storage), 'identity': identity['identity']}
            if existing and existing != desired:
                raise ValueError('registered_archive_changed')
            db.executemany('INSERT OR IGNORE INTO metadata VALUES(?,?)', desired.items())
            db.commit()
            db.close()
        if not self.index.is_file():
            self.db = None
            return
        self.db = sqlite3.connect(f'file:{self.index}?mode=ro', uri=True)
        meta = dict(self.db.execute('SELECT key,value FROM metadata'))
        self.storage = Path(meta['storage'])
        self.identity = meta['identity']

    def check_storage(self):
        if self.storage.resolve() != self.storage or self.storage.is_relative_to(self.root):
            raise ValueError('archive_root_changed')
        marker = self.storage / 'ARCHIVE-IDENTITY.json'
        if marker.is_symlink() or not marker.is_file() or json.loads(marker.read_text()).get('identity') != self.identity:
            raise ValueError('archive_disconnected_or_identity_changed')

    def row(self, name):
        relative(name)
        if self.db is None:
            return None
        return self.db.execute('SELECT path,sha256,size,mode,mtime,atime,flags,xattrs FROM files WHERE path=?', (name,)).fetchone()

    def resolve(self, name):
        row = self.row(name)
        if row is None:
            return None
        self.check_storage()
        p = confined(self.storage, relative(name))
        if not p.is_file() or p.stat().st_size != row[2]:
            raise ValueError('archived_evidence_unavailable')
        return p

    def archive(self, name, expected):
        relative(name)
        self.check_storage()
        source = confined(self.root, relative(name))
        if not source.is_file() or source.is_symlink() or not stat.S_ISREG(source.lstat().st_mode) or source.stat().st_nlink != 1:
            raise ValueError('source_not_exclusive_regular_file')
        if fingerprint(source) != expected:
            raise ValueError('source_changed_since_plan')
        s = source.stat()
        attrs = attributes(source)
        h = digest(source)
        if fingerprint(source) != expected:
            raise ValueError('source_changed_during_hash')
        objects = self.storage / 'objects' / h[:2]
        objects.mkdir(parents=True, exist_ok=True)
        target = confined(objects, Path(h))
        if target.exists():
            key = tuple(fingerprint(target))
            if self.verified.get(h) != key and digest(target) != h:
                raise ValueError('existing_archive_object_corrupt')
        else:
            scratch = objects / ('.partial-' + uuid.uuid4().hex)
            try:
                with source.open('rb') as src, scratch.open('xb') as dst:
                    shutil.copyfileobj(src, dst, 1 << 20)
                    dst.flush()
                    os.fsync(dst.fileno())
                if digest(scratch) != h or fingerprint(source) != expected:
                    raise ValueError('copied_object_verification_failed')
                os.link(scratch, target)
                os.chmod(target, 0o444)
            finally:
                if scratch.exists():
                    scratch.unlink()
        object_before_link = fingerprint(target)
        mirror = confined(self.storage, relative(name))
        mirror.parent.mkdir(parents=True, exist_ok=True)
        if mirror.exists():
            if not os.path.samefile(mirror, target) and digest(mirror) != h:
                raise ValueError('archive_path_collision')
        else:
            os.link(target, mirror)
        if fingerprint(target)[:4] != object_before_link[:4]:
            raise ValueError('archive_object_changed')
        self.verified[h] = tuple(fingerprint(target))
        if mirror.stat().st_size != s.st_size or fingerprint(source) != expected:
            raise ValueError('source_or_archive_changed_before_commit')
        row = (name, h, s.st_size, stat.S_IMODE(s.st_mode), s.st_mtime_ns, s.st_atime_ns, getattr(s, 'st_flags', 0), json.dumps(attrs))
        for directory in {target.parent, mirror.parent}:
            descriptor = os.open(directory, os.O_RDONLY)
            try:
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
        journal = confined(self.storage, Path('catalogue.jsonl'))
        with journal.open('a') as stream:
            stream.write(json.dumps(dict(zip(['path', 'sha256', 'size', 'mode', 'mtime', 'atime', 'flags', 'xattrs'], row))) + '\n')
            stream.flush()
            os.fsync(stream.fileno())
        writer = sqlite3.connect(self.index)
        writer.execute('PRAGMA synchronous=FULL')
        writer.execute('INSERT OR REPLACE INTO files VALUES(?,?,?,?,?,?,?,?)', row)
        writer.commit()
        writer.close()
        self.check_storage()
        if fingerprint(source) != expected or tuple(fingerprint(target)) != self.verified[h]:
            raise ValueError('evidence_changed_before_local_unlink')
        source.unlink()
        return {'path': name, 'sha256': h, 'bytes': s.st_size, 'external_path': str(mirror)}

    def restore(self, name):
        row = self.row(name)
        if row is None:
            raise ValueError('evidence_not_in_archive')
        source = self.resolve(name)
        destination = confined(self.root, relative(name))
        if destination.exists():
            if digest(destination) != row[1]:
                raise ValueError('different_local_evidence_exists')
            return destination
        if shutil.disk_usage(self.root).free < row[2] + (1 << 30):
            raise ValueError('restore_would_exhaust_ssd')
        destination.parent.mkdir(parents=True, exist_ok=True)
        scratch = destination.parent / ('.restore-' + uuid.uuid4().hex)
        try:
            with source.open('rb') as src, scratch.open('xb') as dst:
                shutil.copyfileobj(src, dst, 1 << 20)
                dst.flush()
                os.fsync(dst.fileno())
            if digest(scratch) != row[1]:
                raise ValueError('restore_checksum_mismatch')
            os.chmod(scratch, row[3])
            os.utime(scratch, ns=(row[5], row[4]))
            restore_attributes(scratch, json.loads(row[7]))
            os.link(scratch, destination)
            if hasattr(os, 'chflags'):
                os.chflags(destination, row[6])
        finally:
            if scratch.exists():
                scratch.unlink()
        return destination


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest='action', required=True)
    move = sub.add_parser('move')
    move.add_argument('--plan', type=Path, required=True)
    move.add_argument('--plan-sha256', required=True)
    restore = sub.add_parser('restore')
    restore.add_argument('path')
    sub.add_parser('status')
    args = ap.parse_args()
    if args.action == 'move':
        if digest(args.plan) != args.plan_sha256:
            raise ValueError('plan_changed')
        plan = json.loads(args.plan.read_text())
        if plan['root'] != str(ROOT) or not plan['storage'].startswith('/Volumes/Parthu/MapsService-Archives/'):
            raise ValueError('unapproved_project_or_volume')
        probe = subprocess.run(['diskutil', 'info', '-plist', '/Volumes/Parthu'], capture_output=True, timeout=20, check=True)
        volume = plistlib.loads(probe.stdout)
        if volume.get('VolumeUUID') != plan['volume_uuid'] or volume.get('MountPoint') != '/Volumes/Parthu' or not volume.get('Writable'):
            raise ValueError('external_volume_identity_or_access_changed')
        if shutil.disk_usage('/Volumes/Parthu').free < plan['logical_bytes'] + (1 << 30):
            raise ValueError('insufficient_external_space')
        archive = Catalogue(ROOT, plan['storage'], create=True)
        lock = (archive.index.parent / 'archive.lock').open('a')
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        receipt = args.plan.parent / ('transfer-' + time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()) + '.jsonl')
        moved = total = 0
        try:
            for item in plan['files']:
                path = ROOT / item['path']
                if not path.exists() and archive.row(item['path']) is not None:
                    continue
                result = archive.archive(item['path'], item['fingerprint'])
                with receipt.open('a') as stream:
                    stream.write(json.dumps(result) + '\n')
                    stream.flush()
                    os.fsync(stream.fileno())
                moved += 1
                total += result['bytes']
                if moved % 10 == 0:
                    print(json.dumps({'stage': 'verified_archive', 'files': moved, 'logical_bytes': total, 'ssd_free_bytes': shutil.disk_usage(ROOT).free}), flush=True)
        finally:
            backup = sqlite3.connect(archive.storage / 'index.sqlite')
            archive.db.backup(backup)
            backup.close()
        print(json.dumps({'status': 'passed', 'files_moved': moved, 'logical_bytes': total, 'receipt': str(receipt)}), flush=True)
    else:
        archive = Catalogue(ROOT)
        if args.action == 'restore':
            print(archive.restore(args.path))
        else:
            row = (0, 0) if archive.db is None else archive.db.execute('SELECT count(*),coalesce(sum(size),0) FROM files').fetchone()
            print(json.dumps({'archived_files': row[0], 'logical_bytes': row[1], 'storage': str(archive.storage) if archive.db else None}))


if __name__ == '__main__':
    main()
