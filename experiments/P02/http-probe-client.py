"""Bounded internal-network HTTP probe; runs in an existing pinned tool image."""
import base64
import json
import math
import sys
import time
import urllib.request

base = sys.argv[1]
for attempt in range(30):
    try:
        with urllib.request.urlopen(base+'/catalog',timeout=.5) as response:
            catalog = response.read(1_000_001)
        break
    except OSError:
        time.sleep(.5)
else:
    raise RuntimeError('Martin not ready within bounded probe attempts')
if len(catalog)>1_000_000:
    raise RuntimeError('Catalog exceeds experiment limit')
z=14; x=int((77.6005+180)/360*(2**z))
y=int((1-math.asinh(math.tan(math.radians(12.9735)))/math.pi)/2*(2**z))
with urllib.request.urlopen(base+f'/probe_features/{z}/{x}/{y}',timeout=10) as response:
    tile=response.read(1_000_001)
    tile_info={'z':z,'x':x,'y':y,'status':response.status,'content_type':response.headers.get('Content-Type')}
with urllib.request.urlopen(base+'/probe_features',timeout=10) as response:
    tilejson=response.read(1_000_001)
if not tile or max(len(tile),len(tilejson))>1_000_000:
    raise RuntimeError('Empty tile or HTTP payload above bounded probe limit')
print(json.dumps({'catalog':json.loads(catalog),'tilejson':json.loads(tilejson),
                  'tile_base64':base64.b64encode(tile).decode(),'tile':tile_info}))
