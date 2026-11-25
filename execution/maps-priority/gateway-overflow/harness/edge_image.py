#!/usr/bin/env python3
"""Rebuild the Maps image from this worktree and point only the owned edge at it.

  edge_image.py build TAG   build the Maps image and print its id
  edge_image.py build-at REV TAG
                            build it from commit REV (a temporary detached worktree, removed after)
  edge_image.py use ID      set MAPS_APP_IMAGE in the owned compose.env and recreate only `edge`
  edge_image.py current     print the image id the owned edge runs
"""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
argv, sys.argv = sys.argv[1:], [sys.argv[0]]
import stack as h  # noqa: E402

os.environ['GOROOT'] = str(h.GOROOT)
os.environ['PATH'] = str(h.GOROOT/'bin') + os.pathsep + os.environ['PATH']


def current():
    return subprocess.run(['docker', 'inspect', '--format', '{{.Image}}', h.PROJECT+'-edge-1'], capture_output=True, text=True, timeout=30).stdout.strip()


mode = argv[0]
if mode == 'build':
    print(h.stack.maps_image(h.GOROOT/'bin/go', 'arm64', argv[1]))
elif mode == 'build-at':
    rev, tag = argv[1], argv[2]
    with tempfile.TemporaryDirectory(prefix='maps-edge-rev-') as scratch:
        source = Path(scratch)/'src'
        subprocess.run(['git', 'worktree', 'add', '--detach', str(source), rev], cwd=h.ROOT, check=True, capture_output=True, timeout=120)
        try:
            files = {}
            for name in ('maps-edge', 'maps-spatial', 'maps-routing', 'maps-probe'):
                h.stack.run(h.GOROOT/'bin/go', 'build', '-trimpath', '-o', Path(scratch)/name, f'./cmd/{name}', cwd=source,
                            env={**h.stack.go_environment(), 'GOOS': 'linux', 'GOARCH': 'arm64'})
                files[name] = Path(scratch)/name
            print(h.stack.image_from(source/'deploy/Dockerfile.app', files, tag))
        finally:
            subprocess.run(['git', 'worktree', 'remove', '--force', str(source)], cwd=h.ROOT, check=True, capture_output=True, timeout=120)
elif mode == 'use':
    image = argv[1]
    assert re.fullmatch('sha256:[0-9a-f]{64}', image), 'image id expected'
    env = h.stack.RUNTIME/'compose.env'
    env.write_text(re.sub(r'(?m)^MAPS_APP_IMAGE=.*$', 'MAPS_APP_IMAGE=' + image, env.read_text()))
    subprocess.run([*map(str, h.compose_command()), 'up', '--detach', '--wait', '--wait-timeout', '120', '--no-deps', 'edge'],
                   check=True, capture_output=True, timeout=200)
    print(current())
else:
    print(current())
