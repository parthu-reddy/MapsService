"""Shared access to a hosted deployment target over SSH.

The target (host, login user, private-key path) lives outside Git in
.tools/deploy/<name>/target.json, or the file named by MAPS_DEPLOY_TARGET.
The private key is used in place and never copied. Every remote call is
non-interactive and emits one structured log line (docs/development/TELEMETRY.md):
operation, stage, run_id, elapsed_ms and a finite error_kind. Commands, output
and the key path are never logged. A failed call keeps the tail of its remote
stderr in a private file under the gitignored evidence/ tree and logs only that
file's path (stderr_path), so a `remote_failed` says why without a manual rerun;
a call whose stderr could carry a secret passes retain_stderr=False.
"""
import json
import os
import secrets
import shlex
import stat
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_TARGET = 'oracle-staging'
REQUIRED = {'schema_version', 'name', 'host', 'user', 'ssh_key_path'}
STDERR_DIR = ROOT/'evidence/deploy/remote-stderr'
STDERR_TAIL = 8192


class RemoteError(Exception):
    def __init__(self, kind):
        super().__init__(kind)
        self.kind = kind


def target_path(name=DEFAULT_TARGET):
    explicit = os.environ.get('MAPS_DEPLOY_TARGET')
    return Path(explicit) if explicit else ROOT/'.tools/deploy'/name/'target.json'


def load_target(name=DEFAULT_TARGET):
    path = target_path(name)
    if not path.is_file():
        raise RemoteError('target_missing')
    target = json.loads(path.read_text())
    if not REQUIRED <= set(target) or target['schema_version'] != 1:
        raise RemoteError('target_invalid')
    try:
        path.resolve().relative_to(ROOT)
        inside_repo = True
    except ValueError:
        inside_repo = False
    if inside_repo and subprocess.run(['git', 'check-ignore', '-q', str(path)], cwd=ROOT).returncode != 0:
        raise RemoteError('target_tracked')
    key = Path(target['ssh_key_path'])
    if not key.is_file():
        raise RemoteError('key_missing')
    try:
        key.resolve().relative_to(ROOT)
        raise RemoteError('key_inside_repository')
    except ValueError:
        pass
    if stat.S_IMODE(key.stat().st_mode) & 0o077:
        raise RemoteError('key_permissions_open')
    return target


def log(operation, stage, run_id, started, error_kind=None, stderr_path=None):
    record = dict(operation=operation, stage=stage, run_id=run_id,
                  elapsed_ms=round((time.monotonic()-started)*1000), error_kind=error_kind)
    if stderr_path:
        record['stderr_path'] = stderr_path
    print(json.dumps(record), file=sys.stderr)


def ssh_argv(target):
    # Keepalives: on 1 December a dropped path left a 15-minute upload hanging with the server still waiting, because
    # neither side probed the connection. These bound detection to about a minute.
    return ['ssh', '-i', target['ssh_key_path'], '-o', 'BatchMode=yes', '-o', 'IdentitiesOnly=yes',
            '-o', 'ConnectTimeout=15', '-o', 'StrictHostKeyChecking=yes', '-o', 'ServerAliveInterval=15',
            '-o', 'ServerAliveCountMax=4', f"{target['user']}@{target['host']}"]


def wrapper(root=False):
    """The remote command that runs a script received on stdin. The script is first saved to a private temporary file
    and run from there, so commands inside it (`docker compose exec`, `cp`, ...) cannot read and swallow the rest of the
    script from stdin. With `bash -s` they did: on 1 December the deploy's `up` script exited 0 after its first `exec`,
    and nothing after it ran."""
    body = 'f=$(mktemp) && cat > "$f" && bash "$f" < /dev/null; rc=$?; rm -f "$f"; exit $rc'
    return ('sudo -n bash -c ' if root else 'bash -c ') + shlex.quote(body)


def keep_stderr(operation, stage, run_id, data):
    """Write the last STDERR_TAIL bytes of a failed call's stderr to a private file; return its repository path."""
    STDERR_DIR.mkdir(parents=True, exist_ok=True)
    path = STDERR_DIR/f"{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}-{operation}-{stage}-{run_id}.stderr"
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, 'wb') as file:
        file.write(data[-STDERR_TAIL:])
    return str(path.relative_to(ROOT))


def run(target, script, operation, stage, timeout=300, input=None, root=False, retain_stderr=True):
    """Run a shell script remotely with `bash -s` (as root through non-interactive sudo when `root`); returns stdout.
    Raises RemoteError with a finite kind. On failure the stderr tail is kept (keep_stderr) unless retain_stderr is
    False, for a call whose stderr could echo a secret (a password in a psql error, an OTP, an upload credential)."""
    run_id, started = secrets.token_hex(8), time.monotonic()
    try:
        result = subprocess.run([*ssh_argv(target), wrapper(root)], input=(script if input is None else input).encode(),
                                capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        log(operation, stage, run_id, started, 'timeout')
        raise RemoteError('timeout')
    if result.returncode != 0:
        kind = 'ssh_unavailable' if result.returncode == 255 else 'remote_failed'
        kept = keep_stderr(operation, stage, run_id, result.stderr) if retain_stderr and result.stderr else None
        log(operation, stage, run_id, started, kind, kept)
        raise RemoteError(kind)
    log(operation, stage, run_id, started)
    return result.stdout.decode()


def send_bytes(target, path, data, mode='0644', timeout=600):
    """Write bytes to a root-owned file on the VM. run() executes its stdin as the script, so data goes over a plain ssh
    `cat` into a temporary name that is renamed only when complete. path is a fixed server path, never user input."""
    if not path.startswith('/') or "'" in path or '..' in path.split('/') or not mode.isdigit():
        raise RemoteError('send_path_invalid')
    folder = path.rsplit('/', 1)[0] or '/'
    command = f"sudo -n sh -c 'install -d -m 0700 {folder} && cat > {path}.tmp && chmod {mode} {path}.tmp && mv {path}.tmp {path}'"
    run_id, started = secrets.token_hex(8), time.monotonic()
    try:
        result = subprocess.run([*ssh_argv(target), command], input=data, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        log('remote_send', 'write', run_id, started, 'timeout')
        raise RemoteError('timeout')
    if result.returncode:
        log('remote_send', 'write', run_id, started, 'ssh_unavailable' if result.returncode == 255 else 'remote_failed')
        raise RemoteError('send_failed')
    log('remote_send', 'write', run_id, started)


def read_bytes(target, path, timeout=600):
    """Read a root-readable file from the VM as raw bytes (run() decodes text). path is a fixed server path."""
    if not path.startswith('/') or "'" in path or '..' in path.split('/'):
        raise RemoteError('read_path_invalid')
    run_id, started = secrets.token_hex(8), time.monotonic()
    try:
        result = subprocess.run([*ssh_argv(target), f"sudo -n cat '{path}'"], capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        log('remote_read', 'read', run_id, started, 'timeout')
        raise RemoteError('timeout')
    if result.returncode:
        log('remote_read', 'read', run_id, started, 'ssh_unavailable' if result.returncode == 255 else 'remote_failed')
        raise RemoteError('read_failed')
    log('remote_read', 'read', run_id, started)
    return result.stdout
