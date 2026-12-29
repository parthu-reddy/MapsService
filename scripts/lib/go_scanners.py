"""The Go scanners pinned in tools/go-scanners (its go.mod and go.sum), built on demand by the pinned Go. The application's
own go.mod does not name them, and the checksum database vouches for what is downloaded."""
import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PINS = ROOT/'tools/go-scanners'
MODULES = ('.', 'proxy')  # the Go modules that are served


def environment():
    """As scripts/dev/ci.py sets it, so a run by hand uses the same Go, caches and module files."""
    env = dict(os.environ)
    env.setdefault('GOCACHE', str(ROOT/'.tools/go-cache'))
    env.setdefault('GOPATH', str(ROOT/'.tools/go-path'))
    env.setdefault('GOFLAGS', '-mod=readonly')
    # staticcheck's own results, inside the folder that CI carries from run to run; Go trims only its own two-letter folders.
    env.setdefault('STATICCHECK_CACHE', str(Path(env['GOCACHE'])/'staticcheck'))
    env.update(GOTOOLCHAIN='local', GOTELEMETRY='off')
    go = shutil.which('go') or str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go')
    env['PATH'] = str(Path(go).parent) + os.pathsep + env.get('PATH', '')  # the scanners run `go` themselves
    return go, env


def build(name):
    """(the scanner's executable, the environment to run it in)."""
    go, env = environment()
    done = subprocess.run([go, '-C', str(PINS), 'tool', '-n', name], env=env, capture_output=True, text=True, timeout=280)
    if done.returncode:
        raise ValueError(f'{name} was not built: {done.stderr.strip()[-400:]}')
    return done.stdout.strip(), env
