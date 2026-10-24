"""Discover project-owned sources in the actual integration compile closure."""
from pathlib import Path
import json
import subprocess


def project_inputs(root, go, env, packages, report=None):
    root = Path(root).resolve()
    argv = [str(go), 'list', '-deps', '-test', '-tags', 'integration', '-json', *packages]
    result = subprocess.run(argv, cwd=root, env=env, text=True,
                            capture_output=True, timeout=60, check=True)
    decoder, raw, paths = json.JSONDecoder(), result.stdout, set()
    while raw.strip():
        package, end = decoder.raw_decode(raw.lstrip())
        raw = raw.lstrip()[end:]
        directory = Path(package.get('Dir', '/')).resolve()
        if not directory.is_relative_to(root):
            continue
        relative = directory.relative_to(root)
        if not relative.parts or relative.parts[0] not in {'internal', 'cmd'}:
            continue
        # Include all Go variants/tests in each project package. Retain existing
        # explicit fixture, schema and migration inventories in the caller too.
        paths.update(directory.glob('*.go'))
        for name in package.get('EmbedFiles', []):
            embedded = (directory/name).resolve()
            if not embedded.is_relative_to(root):
                raise ValueError('embedded source escapes project')
            paths.add(embedded)
    paths.add(Path(__file__).resolve())
    if report is not None:
        report.setdefault('commands', []).append(dict(name='project-go-input-closure', argv=argv, exit_code=0))
        report['project_go_closure'] = sorted(str(p.relative_to(root)) for p in paths)
    return sorted(paths)
