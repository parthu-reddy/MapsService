#!/usr/bin/env python3
"""Audit every passed ledger receipt and rebind the inputs that a later source change left behind.

P13-T025 (commit 6e4602308) changed shared source files that many earlier receipts pin. bind_receipt_inputs.py refuses
a receipt that still fails audit_manifest after rebinding. That includes the archive check, which fails while the
evidence archive drive (/Volumes/Parthu) is unmounted. So this script:

- rebinds each passed receipt whose only audit errors are changed or deleted source files (with --plan for every plan whose
  supporting_reports name it);
- leaves receipts that also report archive_disconnected_or_identity_changed queued, and lists them;
- writes the whole-ledger audit (clean / rebound / refused / archive-queued) to --out.

Re-run it after the drive is mounted to finish the queued receipts. Receipts that are already clean are left untouched.
--check audits and classifies only: receipts that would be rebound are listed under "would_rebind" and nothing is written
except --out.
"""
import argparse
import glob
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts/implementation"))
from review_maps_core import Files, audit_manifest  # noqa: E402

LEDGER = ROOT / "execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json"
ARCHIVE = "archive_disconnected_or_identity_changed"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reason")
    parser.add_argument("--check", action="store_true", help="audit only; change no receipt")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if not args.check and not args.reason:
        parser.error("--reason is required unless --check")
    files = Files(ROOT)
    plans = {p: (ROOT / p).read_text() for p in (str(Path(x).relative_to(ROOT)) for x in glob.glob(str(ROOT / "execution/**/PLAN*.json"), recursive=True))}
    out = {"clean": [], "would_rebind": {}, "rebound": {}, "refused": {}, "archive_queued": {}, "other": {}}
    for row in json.loads(LEDGER.read_text())["rows"]:
        receipt = row.get("verified_receipt")
        if row["status"] != "passed" or not receipt:
            continue
        errors = audit_manifest(files, json.loads((ROOT / receipt).read_text()))
        if not errors:
            out["clean"].append(row["scenario_id"])
            continue
        # A deleted source file is a changed one: bind_receipt_inputs.py takes its bytes from history. A missing run output is not.
        moved = [e for e in errors if e.startswith("Digest mismatch: ") or e.startswith("Missing file: ") and not e.split(": ", 1)[1].startswith(("evidence/", "execution/", ".tools/"))]
        rest = sorted(set(errors) - set(moved))
        digests = sorted({e.split(": ", 1)[1] for e in moved})
        if ARCHIVE in rest:
            out["archive_queued"][row["scenario_id"]] = {"receipt": receipt, "digest_mismatches": digests, "errors": rest}
            continue
        if rest:
            out["other"][row["scenario_id"]] = {"receipt": receipt, "errors": rest}
            continue
        if args.check:
            out["would_rebind"][row["scenario_id"]] = {"receipt": receipt, "paths": digests}
            continue
        command = [sys.executable, "scripts/testing/bind_receipt_inputs.py", "--receipt", receipt, "--reason", args.reason]
        for plan, text in plans.items():
            if receipt in text:
                command += ["--plan", plan]
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
        entry = {"receipt": receipt, "paths": digests, "returncode": result.returncode, "output": json.loads(result.stdout) if result.stdout.strip().startswith("{") else result.stdout[-2000:]}
        (out["rebound"] if result.returncode == 0 else out["refused"])[row["scenario_id"]] = entry
    args.out.write_text(json.dumps(out, indent=2) + "\n")
    summary = {k: len(v) for k, v in out.items()}
    print(json.dumps(summary))
    return 1 if out["refused"] or out["other"] else (2 if out["archive_queued"] or out["would_rebind"] else 0)


if __name__ == "__main__":
    raise SystemExit(main())
