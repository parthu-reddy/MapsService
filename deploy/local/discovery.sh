#!/bin/bash
# Owned synthetic local stack only. No downloads, replication or published engine.
set -euo pipefail
[[ ${MAPS_LOCAL_DISCOVERY:-} == owned-local ]]
engine=''; app=''
cleanup() {
 trap - EXIT TERM INT
 [[ -z "$app" ]] || kill -TERM "$app" 2>/dev/null || true
 [[ -z "$engine" ]] || kill -TERM "$engine" 2>/dev/null || true
 pg_ctlcluster 16 main stop -m fast >/dev/null 2>&1 || true
 wait 2>/dev/null || true
}
trap cleanup EXIT
trap 'exit 0' TERM INT
/bin/bash /native-init.sh restore &
engine=$!
python3 - <<'PY'
import time,urllib.request
for _ in range(90):
 try:
  with urllib.request.urlopen('http://127.0.0.1:8080/status?format=json',timeout=1) as r:
   if r.status==200:break
 except OSError:pass
 time.sleep(1)
else:raise SystemExit('Local native search startup unavailable')
PY
runuser -u www-data -- /maps-discovery /run/maps/routing/discovery.json &
app=$!
wait -n "$engine" "$app"
# An unexpected child exit stops the whole namespace. Never leave a healthy
# application listener after the native authority child has stopped.
exit 1
