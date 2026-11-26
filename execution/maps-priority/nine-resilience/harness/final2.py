#!/usr/bin/env python3
"""The second nine-resilience evidence run: XC-T002, P15-T021, P15-T012 and P10-T043, once each.

The first run (final.py, final-20261126T132237Z/) closed five targets; its reports are never touched. This run uses
one fresh owned stack (stack.py up) built from runtime.json maps_head, on a clean committed tree:
withdrawal.py (XC-T002), partition.py (P15-T021), restore.py (P15-T012, last on the stack because it restores the
database volume and recreates the edges), then the native two-graph upgrade probe (P10-T043,
scripts/graphupgrade/probe.py --native-graphs, its own owned fixture). A failure stops the run with its log kept;
reports are never edited after this run (CP-048).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "execution/maps-priority/nine-resilience"
HERE = Path(__file__).resolve().parent
STEPS = [
    ("withdrawal", [sys.executable, str(HERE / "withdrawal.py")], ["XC-T002-runtime.json"]),
    ("partition", [sys.executable, str(HERE / "partition.py")], ["P15-T021-runtime.json"]),
    ("restore", [sys.executable, str(HERE / "restore.py")], ["P15-T012-runtime.json"]),
    ("graphupgrade", [sys.executable, "scripts/graphupgrade/probe.py", "--native-graphs"], []),
]


def utc():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def main():
    runtime = json.loads((OUT / "runtime.json").read_text())
    source = ("cmd", "internal", "deploy", "scripts", "config", "go.mod", "go.sum", "web")
    moved = subprocess.run(["git", "-C", ROOT, "diff", "--name-only", runtime["maps_head"], "HEAD", "--", *source], capture_output=True, text=True, check=True).stdout.split()
    dirty = subprocess.run(["git", "-C", ROOT, "status", "--porcelain", "--", *source, "execution/maps-priority/nine-resilience/harness"], capture_output=True, text=True, check=True).stdout.strip()
    assert not moved and not dirty, ("source changed since the stack was built, or the tree is dirty", moved, dirty[:300])
    for _, _, reports in STEPS:
        for name in reports:
            assert not (OUT / name).exists(), ("a report from an earlier run is present", name)
    started = utc()
    final = OUT / ("final2-" + started.replace(":", "").replace("-", ""))
    final.mkdir()
    (OUT / "final2-started.txt").write_text(started + "\n")
    steps = []
    for label, args, reports in STEPS:
        t = time.monotonic()
        log = final / f"{label}.log"
        with log.open("w") as handle:
            code = subprocess.run(args, cwd=ROOT, env=os.environ, stdout=handle, stderr=subprocess.STDOUT, timeout=2400).returncode
        steps.append({"step": label, "exit": code, "expected_exit": 0, "seconds": round(time.monotonic() - t, 1), "log": log.name})
        if code != 0:
            (final / "steps.json").write_text(json.dumps(steps, indent=2) + "\n")
            raise SystemExit(f"{label} exited {code}; see {log}")
        for name in reports:
            report = json.loads((OUT / name).read_text())
            assert report["passed"] is True and report["production_ready"] is False, name
            (final / name).write_bytes((OUT / name).read_bytes())
        if label == "graphupgrade":
            # The probe streams one JSON event per line, then prints its result as one indented object last.
            text = log.read_text()
            evidence = json.loads(text[text.rindex("\n{\n") + 1:])["evidence"]
            report = json.loads((ROOT / evidence / "report.json").read_text())
            assert report["outcome"] == "passed_graph_upgrade_domain" and not report.get("errors"), report.get("outcome")
            assert "EngineBuiltCataloguesAndReviewedUpgrade/ControlGraphCompatibility" in report["integration_cases_passed"], report["integration_cases_passed"]
            shutil.copyfile(ROOT / evidence / "report.json", final / "P10-T043-graph-upgrade-report.json")
            shutil.copyfile(ROOT / evidence / "native/policy-graph-compatibility.json", final / "P10-T043-policy-graph-compatibility.json")
            steps[-1]["evidence"] = evidence
    # partition.py retains its raw observations as logs/partition-observations-<since>.json.
    for path in sorted(OUT.glob("logs/partition-observations-*.json")):
        if path.stem.removeprefix("partition-observations-") >= started.replace(":", ""):
            shutil.copyfile(path, final / path.name)
    (final / "runtime.json").write_bytes((OUT / "runtime.json").read_bytes())
    (final / "steps.json").write_text(json.dumps(steps, indent=2) + "\n")
    (OUT / "final2-finished.txt").write_text(utc() + "\n")
    print(json.dumps({"final": final.name, "steps": steps}))


if __name__ == "__main__":
    main()
