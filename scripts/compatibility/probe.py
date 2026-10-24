#!/usr/bin/env python3
"""P12-W05 compatibility on the existing isolated actual-store workflow harness."""
from pathlib import Path
import subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
if __name__=='__main__':
 sys.path.insert(0,str(ROOT/'scripts/workflows'))
 from fixtures import check
 check()
 raise SystemExit(subprocess.call([sys.executable,str(ROOT/'scripts/implementation/probe_metadata_browser.py'),'--workflows','--compatibility',*sys.argv[1:]],cwd=ROOT))
