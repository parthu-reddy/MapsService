#!/usr/bin/env python3
"""Check the adopted phase-zero contract against preserved main-plan inputs."""
from pathlib import Path
import json
from phase0_contracts import validate_bundle

root=Path(__file__).resolve().parents[1]
errors=validate_bundle(root)
print(json.dumps({'passed':not errors,'errors':errors,'scope':'Engineering-contract consistency only; no production readiness claim.'},indent=2))
raise SystemExit(1 if errors else 0)
