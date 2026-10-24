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

probe=json.load(open('/data/route-probe.json'));shape=probe['shape']
locations=[dict(shape[0],minimum_reachability=0,radius=25),dict(shape[-1],minimum_reachability=0,radius=25)]
cases={
    'route':{'locations':locations,'costing':'auto','units':'kilometers'},
    'sources_to_targets':{'sources':locations,'targets':locations,'costing':'auto','units':'kilometers'},
    'trace_attributes':{'shape':shape,
                        'shape_match':'map_snap','costing':'auto','units':'kilometers'},
}
results={}
for endpoint,payload in cases.items():
    code,body=fetch(engine+'/'+endpoint,payload)
    results[endpoint]={'request':payload,'http_status':code,'response':json.loads(body)}
route=results['route']['response']['trip'];matrix=results['sources_to_targets']['response']['sources_to_targets'];trace=results['trace_attributes']['response'];assert route['status']==0 and route['summary']['length']>0;assert matrix[0][1]['time']>0 and matrix[0][0]['time']==0;assert len(trace['edges'])>0;assert all(e['way_id']==probe['way_id'] for e in trace['edges'])
z,x,y=probe['tile'];code,tile=fetch(tiles+'/fixture/'+str(z)+'/'+str(x)+'/'+str(y))
_,tilejson=fetch(tiles+'/fixture')
print(json.dumps({'status':json.loads(status),'catalog':json.loads(catalog),'engine':results,
                  'tile':{'http_status':code,'z':z,'x':x,'y':y,'base64':base64.b64encode(tile).decode()},
                  'tilejson':json.loads(tilejson),'independent_source_way':probe['way_id'],'domain_assertions':['route success and positive distance','matrix positive off-diagonal and zero diagonal','trace returns matched edges','every matched edge retains the independent source way ID']}))
