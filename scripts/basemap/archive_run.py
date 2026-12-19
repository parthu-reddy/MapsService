#!/usr/bin/env python3
"""Which retained W01 archive build a probe should serve: the one named, otherwise the newest current one."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def current(report,root=ROOT):
    """A passed build whose archive and recorded inputs still have the bytes it recorded."""
    try:
        d=json.loads(report.read_text())
        return (d['status']=='passed' and sha(report.parent/'archive/basemap.mbtiles')==d['archive']['sha256']
                and all(sha(root/n)==h for n,h in d['inputs_sha256'].items()))
    except (OSError,ValueError,KeyError):return False
def resolve(named=None,root=ROOT):
    runs=root/'evidence/P06/archive-runs'
    candidates=[Path(named).resolve()] if named else sorted(runs.glob('*/build-a/report.json'),reverse=True)
    for report in candidates:
        report.relative_to(runs.resolve() if named else runs)
        if current(report,root):return report
    raise ValueError('stale W01 archive' if named else 'no current W01 archive; run python3 scripts/basemap/probe.py')
