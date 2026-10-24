"""Bounded real endpoint probes, run only on a private Docker experiment network."""
import base64
import json
import sys
import time
import urllib.request

engine,tiles=sys.argv[1:3]


def fetch(url,payload=None):
    body=None if payload is None else json.dumps(payload).encode()
    request=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json'} if body else {})
    with urllib.request.urlopen(request,timeout=10) as response:
        result=response.read(1_000_001)
        if len(result)>1_000_000:raise ValueError('Fixture response exceeds byte cap')
        return response.status,result


for attempt in range(30):
    try:
        _,status=fetch(engine+'/status');_,catalog=fetch(tiles+'/catalog');break
    except OSError:time.sleep(.5)
else:raise RuntimeError('Native services did not become ready')

locations=[{'lat':12.970,'lon':77.591,'minimum_reachability':0,'radius':5},
           {'lat':12.970,'lon':77.609,'minimum_reachability':0,'radius':5}]
cases={
    'route':{'locations':locations,'costing':'auto','units':'kilometers'},
    'sources_to_targets':{'sources':locations,'targets':locations,'costing':'auto','units':'kilometers'},
    'trace_attributes':{'shape':[{'lat':12.970,'lon':77.591},{'lat':12.970,'lon':77.600},{'lat':12.970,'lon':77.609}],
                        'shape_match':'map_snap','costing':'auto','units':'kilometers'},
}
results={}
for endpoint,payload in cases.items():
    code,body=fetch(engine+'/'+endpoint,payload)
    results[endpoint]={'request':payload,'http_status':code,'response':json.loads(body)}
code,tile=fetch(tiles+'/fixture/14/11723/7596')
_,tilejson=fetch(tiles+'/fixture')
print(json.dumps({'status':json.loads(status),'catalog':json.loads(catalog),'engine':results,
                  'tile':{'http_status':code,'z':14,'x':11723,'y':7596,'base64':base64.b64encode(tile).decode()},
                  'tilejson':json.loads(tilejson)}))
