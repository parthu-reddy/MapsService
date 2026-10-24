#!/usr/bin/env python3
"""P12-W01 actual private-store/rendered map composition with explicit public replay."""
from pathlib import Path
import subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
if __name__=='__main__':
 from fixtures import check
 check()
 raise SystemExit(subprocess.call([sys.executable,str(ROOT/'scripts/implementation/probe_metadata_browser.py'),'--workflows',*sys.argv[1:]],cwd=ROOT))
