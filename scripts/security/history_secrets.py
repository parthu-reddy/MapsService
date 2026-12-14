#!/usr/bin/env python3
"""Scan every blob reachable from any ref (the whole history) for high-confidence secrets before the repository is made
public (memory rule, 14 Dec 2026: Actions billing → public, run, private). Prints the pattern name, blob id and the paths
it was committed under, never the matched value. Exit 1 when anything is found, 0 when clean.

  python3 scripts/security/history_secrets.py [--allow FILE]

--allow: a JSON list of {"pattern", "path"} pairs already reviewed as non-secrets (fixtures, documented examples)."""
import argparse
import json
import re
import subprocess
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PATTERNS = {
    'private_key': re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH |DSA |ENCRYPTED )?PRIVATE KEY-----\s*\n\s*[A-Za-z0-9+/=]{40}'),
    'github_token': re.compile(rb'\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}\b|\bgithub_pat_[A-Za-z0-9_]{60,}\b'),
    'aws_access_key': re.compile(rb'\bAKIA[0-9A-Z]{16}\b'),
    'slack_token': re.compile(rb'\bxox[abposr]-[A-Za-z0-9-]{10,}\b'),
    'google_api_key': re.compile(rb'\bAIza[0-9A-Za-z_-]{35}\b'),
    'dsn_with_password': re.compile(rb'\b(?:postgres|postgresql|mysql|redis|amqp|mongodb)(?:\+\w+)?://[^\s:/@"\']+:(?!\$|\{|<|\*|password@|pass@|secret@|changeme@|example)[^\s@/"\']{6,}@'),
    'jwt': re.compile(rb'\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{20,}\b'),
    'load_user_phone': re.compile(rb'(?<![0-9])8000000?(?:48[1-6]|0[0-9]{3}|[1-4][0-9]{2}|500)(?![0-9])'),
    'oci_auth_token_assignment': re.compile(rb'(?i)\b(?:OCIR_TOKEN|AUTH_TOKEN|API_KEY|SECRET_KEY|PASSWORD)\s*[=:]\s*["\']?(?!\$|\{|<|\*|xxx|changeme|example|REDACTED)[A-Za-z0-9+/_.;:<>()-]{12,}'),
}
MAX_BLOB = 8 << 20


def blobs():
    """{blob id: set of paths} for every blob reachable from any ref."""
    out = subprocess.run(['git', '-C', str(ROOT), 'rev-list', '--objects', '--all'], capture_output=True, check=True).stdout
    found = {}
    for line in out.decode(errors='replace').splitlines():
        oid, _, path = line.partition(' ')
        if path:
            found.setdefault(oid, set()).add(path)
    kinds = subprocess.run(['git', '-C', str(ROOT), 'cat-file', '--batch-check=%(objectname) %(objecttype) %(objectsize)'],
                           input='\n'.join(found).encode(), capture_output=True, check=True).stdout.decode().splitlines()
    return {oid: found[oid] for oid, kind, size in (k.split() for k in kinds) if kind == 'blob' and int(size) <= MAX_BLOB}


def contents(oids):
    # Feed ids from a thread: writing them all before reading deadlocks once git's output pipe fills.
    proc = subprocess.Popen(['git', '-C', str(ROOT), 'cat-file', '--batch'], stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def feed():
        proc.stdin.write(('\n'.join(oids) + '\n').encode())
        proc.stdin.close()
    threading.Thread(target=feed, daemon=True).start()
    for _ in oids:
        oid, _, size = proc.stdout.readline().decode().split()
        data = proc.stdout.read(int(size))
        proc.stdout.read(1)
        yield oid, data
    proc.wait()


def scan(allowed=()):
    allowed = {(a['pattern'], a['path']) for a in allowed}
    table = blobs()
    hits = []
    for oid, data in contents(list(table)):
        for name, pattern in PATTERNS.items():
            if pattern.search(data):
                paths = sorted(p for p in table[oid] if (name, p) not in allowed)
                if paths:
                    hits.append(dict(pattern=name, blob=oid, paths=paths))
    return len(table), hits


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--allow', type=Path)
    args = parser.parse_args(argv)
    count, hits = scan(json.loads(args.allow.read_text()) if args.allow else ())
    print(json.dumps(dict(operation='history_secrets', blobs=count, findings=len(hits), hits=hits), indent=1))
    return 1 if hits else 0


if __name__ == '__main__':
    sys.exit(main())
