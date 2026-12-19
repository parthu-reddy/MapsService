#!/bin/bash
# Re-run the browser evidence for P12-T029 / P15-T025 locally. Needs Docker running and the pinned PostGIS, Martin, Planetiler and
# Valhalla images. Usage: run-all.sh <absolute path to the W01 archive build-a report.json> <log directory>
set -u
ARCHIVE="$1"; LOGS="$2"; mkdir -p "$LOGS"; cd "$(dirname "$0")/../../.."
run() { name="$1"; shift; "$@" > "$LOGS/$name.log" 2>&1; echo "$name exit $?" | tee -a "$LOGS/summary.txt"; }
for base in / /maps-service/; do
  tag=$([ "$base" = / ] && echo root || echo sub)
  run compat_$tag python3 scripts/compatibility/probe.py --base "$base" --archive-report "$ARCHIVE"
  # One project per run: five together exceed the 900-second global timeout.
  for p in chromium-desktop firefox-desktop webkit-desktop chromium-android-emulated webkit-ios-emulated; do
    run workflows_${tag}_$p python3 scripts/implementation/probe_metadata_browser.py --workflows --base "$base" --project $p --archive-report "$ARCHIVE"
  done
  run independent_$tag python3 scripts/independentmaps/probe.py --base "$base" --archive-report "$ARCHIVE"
done
for n in 1 2 3 4 5; do
  run firefox_keyboard_$n python3 scripts/compatibility/probe.py --base /maps-service/ --project firefox-desktop --grep keyboard --archive-report "$ARCHIVE"
done
