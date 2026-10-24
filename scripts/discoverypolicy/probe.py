#!/usr/bin/env python3
"""Reuse the real discovery fixture for P11-W03 coverage/labels, no publication."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts/discovery'))
from probe import main
if __name__=='__main__':raise SystemExit(main('policy'))
