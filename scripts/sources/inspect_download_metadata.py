#!/usr/bin/env python3
"""Read selected macOS download metadata for the already supplied postal files.

Only exact upload filenames and their counterparts in Downloads are inspected.
No remote request, new acquisition or source admission is performed.
"""
from pathlib import Path
import datetime
import hashlib
import json
import plistlib
import subprocess
import urllib.parse

ROOT = Path(__file__).resolve().parents[2]
UPLOADS = ROOT / 'phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/resources'
DOWNLOADS = Path('/Users/parthureddy/Downloads')
KEYS = ['com.apple.metadata:kMDItemWhereFroms', 'com.apple.metadata:kMDItemDownloadedDate']


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def clean(value):
    if isinstance(value, datetime.datetime):
        # plist dates are UTC; do not confuse them with dataset effective dates.
        return value.replace(tzinfo=datetime.timezone.utc).isoformat()
    if isinstance(value, list):
        return [clean(v) for v in value]
    if isinstance(value, str) and value.startswith(('http://', 'https://')):
        parsed = urllib.parse.urlsplit(value)
        host = parsed.hostname or ''
        if parsed.port:
            host += ':' + str(parsed.port)
        return urllib.parse.urlunsplit((parsed.scheme, host, parsed.path, '', ''))
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    raise ValueError('Unexpected metadata plist value')


def main():
    rid = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = ROOT / 'evidence/P01/download-metadata' / rid
    out.mkdir(parents=True)
    report = {
        'run_id': rid, 'started_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'command': ['python3', 'scripts/sources/inspect_download_metadata.py'],
        'scope': 'Read-only whitelisted filesystem/download metadata and byte identity of exact already-uploaded postal filenames. No network, publisher/terms verification or production admission.',
        'inputs_sha256': {str(Path(__file__).relative_to(ROOT)): sha(Path(__file__))},
        'metadata_provider': '/usr/bin/xattr -px <whitelisted attribute> <exact file>',
        'url_redaction': 'Userinfo, query and fragment omitted before evidence persistence.',
        'files': [], 'errors': [], 'production_admitted': False,
        'initial_observations': [
            'Initial os.getxattr attempt failed: this macOS Python build has no os.getxattr. No metadata was collected by that attempt.',
            'Uploaded KML has no WhereFroms xattr; exact Downloads counterpart has that attribute. Missing copied xattrs are retained as missing, never invented.',
        ],
    }
    for upload in sorted(UPLOADS.iterdir()):
        if not upload.is_file() or upload.name.startswith('.') or upload.suffix == '.pbf':
            continue
        digest = sha(upload)
        row = {'uploaded_name': upload.name, 'upload_path': str(upload.relative_to(ROOT)),
               'upload_sha256': digest, 'observations': []}
        for path, role in [(upload, 'provided_copy'), (DOWNLOADS / upload.name, 'exact_downloads_filename')]:
            observation = {'path': str(path), 'role': role, 'exists': path.is_file()}
            row['observations'].append(observation)
            if not path.is_file():
                continue
            stat = path.stat()
            actual = digest if path == upload else sha(path)
            observation.update(bytes=stat.st_size, sha256=actual, matches_uploaded_bytes=actual == digest,
                               filesystem_modified_at_utc=datetime.datetime.fromtimestamp(stat.st_mtime, datetime.timezone.utc).isoformat(),
                               filesystem_created_at_utc=datetime.datetime.fromtimestamp(stat.st_birthtime, datetime.timezone.utc).isoformat(),
                               date_scope='Local file creation/modification, not source release/effective dates.', attributes={})
            for key in KEYS:
                result = subprocess.run(['/usr/bin/xattr', '-px', key, str(path)], capture_output=True, text=True, timeout=5)
                if result.returncode:
                    observation['attributes'][key] = {'status': 'unavailable', 'exit_code': result.returncode,
                        'reason': 'attribute_absent' if 'No such xattr' in result.stderr else 'read_failed'}
                    if 'No such xattr' not in result.stderr:
                        report['errors'].append('Metadata read failed for ' + upload.name + ': ' + key)
                    continue
                try:
                    value = clean(plistlib.loads(bytes.fromhex(result.stdout)))
                    observation['attributes'][key] = {'status': 'read', 'value': value,
                        'provenance_binding': 'matches_uploaded_bytes' if actual == digest else 'different_bytes_not_attributed_to_upload'}
                except (ValueError, plistlib.InvalidFileException) as error:
                    report['errors'].append(upload.name + ': invalid metadata plist: ' + type(error).__name__)
        report['files'].append(row)
    report.update(finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  outcome='failed_metadata_inspection' if report['errors'] else 'inspected_local_download_metadata_not_admitted')
    (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'evidence': str(out.relative_to(ROOT)), 'outcome': report['outcome'],
                      'postal_files': len(report['files']), 'download_counterparts_matching': sum(
                          o.get('matches_uploaded_bytes', False) for r in report['files'] for o in r['observations'] if o['role'] == 'exact_downloads_filename'),
                      'where_froms_read': sum(o['attributes'][KEYS[0]]['status'] == 'read' for r in report['files'] for o in r['observations'] if o['exists']),
                      'errors': report['errors']}, indent=2))
    return bool(report['errors'])


if __name__ == '__main__':
    raise SystemExit(main())
