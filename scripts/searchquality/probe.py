#!/usr/bin/env python3
"""English-only native corpus and bounded candidate checks; no publication."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from native_probe import main
if __name__ == '__main__':
    raise SystemExit(main())
