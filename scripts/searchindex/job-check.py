"""Native QA only: exact independent source canaries and private DB identity."""
import json
import subprocess
import sys
import time
import urllib.parse
import urllib.request

canaries = json.load(open(sys.argv[1]))
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
def fetch(path):
    with opener.open('http://127.0.0.1:8080' + path, timeout=2) as response:
        raw = response.read(65537)
        assert len(raw) <= 65536
        return json.loads(raw)
for attempt in range(100):
    try:
        status = fetch('/status?format=json')
        assert status['status'] == 0 and status['software_version'] == '5.3.2'
        break
    except OSError:
        time.sleep(.1)
else:
    raise ValueError('native readiness deadline')
def match(result, c):
    return result['osm_type'] == c['osm_type'] and result['osm_id'] == c['osm_id'] and result['name'] == c['query'] and float(result['lon']) == c['lon'] and float(result['lat']) == c['lat']
for c in canaries:
    results = fetch('/search?format=jsonv2&limit=5&q=' + urllib.parse.quote(c['query']))
    assert any(match(result, c) for result in results), 'source canary mismatch'
    reverse = fetch('/reverse?format=jsonv2&lat=' + str(c['lat']) + '&lon=' + str(c['lon']))
    assert match(reverse, c), 'reverse source canary mismatch'
def sql(statement, user='www-data', success=True):
    p = subprocess.run(['runuser', '-u', user, '--', 'psql', '-h', '/var/run/postgresql', '-d', 'nominatim', '-At', '-v', 'ON_ERROR_STOP=1', '-c', statement], text=True, capture_output=True, timeout=3)
    assert (p.returncode == 0) == success, 'native role/query contract'
    return p.stdout.strip()
marker = sql('SELECT job_key,source_sha256 FROM maps_search_job_release WHERE singleton')
assert marker == sys.argv[2] + '|' + sys.argv[3], 'native marker mismatch'
system_id = sql('SELECT system_identifier::text FROM pg_control_system()')
for table in ['placex', 'maps_search_job_release']:
    sql('DELETE FROM ' + table, success=False)
print(json.dumps(dict(status='passed', canaries_passed=len(canaries), database_system_id=system_id, job_key=sys.argv[2], source_sha256=sys.argv[3], read_only=True)))
