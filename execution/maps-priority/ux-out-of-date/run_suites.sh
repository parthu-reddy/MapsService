#!/bin/bash
# Runs browser suites of the out-of-date checks one at a time and prints each result with its evidence folder.
# Usage, from the repository root: execution/maps-priority/ux-out-of-date/run_suites.sh map4 publication …
# Results: evidence/acceptance/ux-out-of-date-runs/<name>.txt and .log, and one line per run in recorded.txt there (folders for rerun.py).
set -u
here=execution/maps-priority/ux-out-of-date; out=evidence/acceptance/ux-out-of-date-runs; mkdir -p "$out"
export MAPS_E2E_MAX_FAILURES=0 MAPS_E2E_ANGLE=metal
archive="--archive-report evidence/P06/archive-runs/20261223T185245.086361Z/build-a/report.json"
bridge=evidence/P10/native-road-runs/20261023T082453.521482Z/results
lock=$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")/.tools/browser-run-record.lock
one() { # name, a test title in the wanted report, command
  local name=$1 title=$2 code found; shift 2
  if [ "$(sysctl -n kern.memorystatus_vm_pressure_level)" -ge 2 ]; then echo "$name not started: the Mac is short of memory (CP-154)"; return; fi
  touch "$out/$name.start"
  /usr/bin/lockf -k "$lock" "$@" > "$out/$name.log" 2>&1; code=$?
  found=$(find evidence -name playwright.json -newer "$out/$name.start" -not -path '*/data/*' -exec grep -l "$title" {} + 2>/dev/null | tail -1)
  : > "$out/$name.txt"
  if [ -n "$found" ]; then python3 $here/summary.py "$(dirname "$found")" 420 >> "$out/$name.txt"; echo "$name $(dirname "$found")" >> "$out/recorded.txt"; fi
  echo "$(date +%H:%M) $name: $(grep -c '^passed' "$out/$name.txt") passed, $(grep -cE '^(failed|timedOut|interrupted)' "$out/$name.txt") failed, exit $code"
}
for suite in "$@"; do case $suite in
  map) one map 'coordinate precision' python3 scripts/mapexperience/probe.py --base / ;;
  map-scale) one map-scale 'coordinate precision' python3 scripts/mapexperience/probe.py --base / --grep 'coordinate precision' ;;
  publication) one publication 'reviewed area publication' python3 scripts/arearevisions/probe.py --browser $archive ;;
  saved) one saved 'save reload and canonical' python3 scripts/areasaved/probe.py --base / $archive ;;
  studio) one studio 'explicit canonical import' python3 scripts/areaeditor/probe.py --grep 'explicit canonical import|invalid CRS|native desktop vertex drag' $archive ;;
  extension) one extension 'unadmitted extension' python3 scripts/areaeditor/probe.py --unadmitted-extension --grep 'unadmitted extension' $archive ;;
  compatibility) one compatibility 'controls, status regions' python3 scripts/implementation/probe_metadata_browser.py --compatibility $archive ;;
  roads) one roads 'single closed physical edge' python3 scripts/implementation/probe_roads.py --native-bridge $bridge --browser --closed-loop --grep 'single closed physical edge|keyboard controls' $archive ;;
  postal) one postal 'search pages exact' python3 scripts/postalexplorer/probe.py --base / ;;
  search) one search 'submit suggestions' python3 scripts/searchui/probe.py ;;
  directions) one directions 'native alternatives' python3 scripts/directions/probe.py --saved-selection ;;
  *) echo "unknown suite: $suite"; exit 2 ;;
esac; done
