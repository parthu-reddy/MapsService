#!/usr/bin/env python3
"""Independently verify a measured native preview archive, not wrapper status."""
from pathlib import Path
import argparse
import hashlib
import json
import sqlite3

ROOT=Path(__file__).resolve().parents[2]


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--build-report',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True)
    a=ap.parse_args()
    r=json.loads(a.build_report.read_text())
    native=[c for c in r['commands'] if c['stage']=='native_build']
    state=json.loads((a.build_report.parent/'worker-state.stdout').read_text())
    if len(native)!=1 or native[0]['exit_code'] or state['ExitCode'] or state.get('OOMKilled'):
        raise ValueError('native build did not complete')
    archive=ROOT/r['archive']
    if sha(archive)!=r['archive_sha256'] or archive.stat().st_size!=r['archive_bytes']:
        raise ValueError('archive identity mismatch')
    profile=ROOT/'experiments/P02/bengaluru-city/profile.yml'
    if sha(profile)!=r['inputs_sha256'][str(profile.relative_to(ROOT))]:
        raise ValueError('profile drift')
    with sqlite3.connect('file:'+str(archive.resolve())+'?mode=ro',uri=True) as db:
        if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':
            raise ValueError('archive integrity failure')
        tiles=db.execute('SELECT count(*) FROM tiles').fetchone()[0]
        zooms=dict(db.execute('SELECT zoom_level,count(*) FROM tiles GROUP BY zoom_level'))
        metadata=dict(db.execute('SELECT name,value FROM metadata'))
    if tiles!=r['tile_count'] or int(metadata['minzoom'])!=8 or int(metadata['maxzoom'])!=14 or not 0<r['worker_peak_bytes']<r['budget']['memory_bytes']:
        raise ValueError('archive/resource contract mismatch')
    value=dict(status='passed',archive=r['archive'],archive_sha256=sha(archive),archive_bytes=archive.stat().st_size,tile_count=tiles,tiles_by_zoom=zooms,
               worker_peak_bytes=r['worker_peak_bytes'],native_build_elapsed_seconds=native[0]['elapsed_seconds'],native_build_exit_code=0,
               profile_sha256=sha(profile),build_report=str(a.build_report.resolve().relative_to(ROOT)),build_report_sha256=sha(a.build_report),
               original_wrapper_status=r['status'],original_wrapper_errors=r['errors'],
               scope='Independent verification of retained native archive/resources. Preserve any wrapper recording failure separately; no source/production admission.')
    if a.output.exists():
        raise ValueError('verification output already exists')
    a.output.write_text(json.dumps(value,indent=2)+'\n')
    print(json.dumps(value,indent=2))


if __name__=='__main__':
    main()
