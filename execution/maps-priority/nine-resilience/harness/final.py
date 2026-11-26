#!/usr/bin/env python3
"""The nine-resilience evidence run: every closing harness once, on one fresh owned stack (stack.py up).

Order: heavy.py (P14-T019, P09-T029), outbox.py (P08-T041), the planted stale watermark (must fail on its
comparison oracle: CP-065), nodeloss.py (P15-T015), restart.py (P12-T030, last because it restarts every tier).
A harness failure stops the run with its log kept; reports are never edited after this run (CP-048).
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "execution/maps-priority/nine-resilience"
HERE = Path(__file__).resolve().parent
STEPS = [
    ("heavy", ["heavy.py"], {}, 0, ["P14-T019-runtime.json", "P09-T029-runtime.json"]),
    ("outbox", ["outbox.py"], {}, 0, ["P08-T041-runtime.json"]),
    ("outbox-plant-stale-watermark", ["outbox.py"], {"P08_T041_PLANT": "stale-watermark"}, 1, []),
    ("nodeloss", ["nodeloss.py"], {}, 0, ["P15-T015-runtime.json"]),
    ("restart", ["restart.py"], {}, 0, ["P12-T030-runtime.json"]),
]


def utc():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def main():
    runtime = json.loads((OUT / "runtime.json").read_text())
    # The stack's images come from runtime maps_head; later commits may only touch harnesses and documents.
    source = ("cmd", "internal", "deploy", "scripts", "config", "go.mod", "go.sum", "web")
    moved = subprocess.run(["git", "-C", ROOT, "diff", "--name-only", runtime["maps_head"], "HEAD", "--", *source], capture_output=True, text=True, check=True).stdout.split()
    dirty = subprocess.run(["git", "-C", ROOT, "status", "--porcelain", "--", *source, "execution/maps-priority/nine-resilience/harness"], capture_output=True, text=True, check=True).stdout.strip()
    assert not moved and not dirty, ("source changed since the stack was built, or the tree is dirty", moved, dirty[:300])
    for _, _, _, _, reports in STEPS:
        for name in reports:
            assert not (OUT / name).exists(), ("a report from an earlier run is present", name)
    started = utc()
    run = started.replace(":", "").replace("-", "")
    final = OUT / ("final-" + run)
    final.mkdir()
    (OUT / "final-started.txt").write_text(started + "\n")
    steps = []
    for label, args, env, expected, reports in STEPS:
        t = time.monotonic()
        log = final / f"{label}.log"
        with log.open("w") as handle:
            code = subprocess.run([sys.executable, *args], cwd=HERE, env={**os.environ, **env}, stdout=handle, stderr=subprocess.STDOUT, timeout=1800).returncode
        steps.append({"step": label, "exit": code, "expected_exit": expected, "seconds": round(time.monotonic() - t, 1), "log": log.name})
        if label.startswith("outbox-plant"):
            assert "redelivery changed persisted state" in log.read_text(), "the planted defect did not fail on its comparison oracle"
        if code != expected:
            (final / "steps.json").write_text(json.dumps(steps, indent=2) + "\n")
            raise SystemExit(f"{label} exited {code}, expected {expected}; see {log}")
        for name in reports:
            report = json.loads((OUT / name).read_text())
            assert report["passed"] is True and report["production_ready"] is False, name
            (final / name).write_bytes((OUT / name).read_bytes())
    (final / "runtime.json").write_bytes((OUT / "runtime.json").read_bytes())
    (final / "steps.json").write_text(json.dumps(steps, indent=2) + "\n")
    (OUT / "final-finished.txt").write_text(utc() + "\n")
    print(json.dumps({"final": final.name, "steps": steps}))


if __name__ == "__main__":
    main()
