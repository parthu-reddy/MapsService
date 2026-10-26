"""Native checks in an owned network-disabled engine container."""
import json,math,subprocess,sys,time,urllib.parse,urllib.request
mode=sys.argv[1];oracle=json.load(open('/oracle.json'))
def fetch(path,port,body=None):
    data=None if body is None else json.dumps(body).encode()
    req=urllib.request.Request('http://127.0.0.1:'+str(port)+path,data=data,headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=15) as response:
        raw=response.read((1<<20)+1)
        if len(raw)>1<<20:raise ValueError('response budget')
        return json.loads(raw)
def ready(port,path):
    for _ in range(150):
        try:return fetch(path,port)
        except OSError:time.sleep(.2)
    raise ValueError('native readiness deadline')
if mode=='routing':
    process=subprocess.Popen(['valhalla_service','/output/valhalla.json','1'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        ready(8002,'/status');results=[]
        for route in oracle['routes']:
            result=fetch('/route',8002,dict(locations=[dict(lon=p[0],lat=p[1]) for p in [route['start'],route['end']]],costing='auto'))
            metres=result['trip']['summary']['length']*1000
            if not route['expected_min']<=metres<=route['expected_max']:raise ValueError('independent source route bound')
            results.append(dict(route,metres=metres))
        print(json.dumps(dict(status='passed',routes=results)))
    finally:
        process.terminate()
        try:process.wait(timeout=3)
        except subprocess.TimeoutExpired:process.kill();process.wait(timeout=3)
elif mode=='search':
    ready(8080,'/status?format=json');results=[]
    for c in oracle['canaries']:
        found=fetch('/lookup?format=jsonv2&osm_ids=N'+str(c['osm_id']),8080)
        matching=[r for r in found if r['osm_type']==c['osm_type'] and r['osm_id']==c['osm_id']]
        if len(matching)!=1:raise ValueError('source ID not in native index')
        r=matching[0]
        if abs(float(r['lon'])-c['lon'])>1e-7 or abs(float(r['lat'])-c['lat'])>1e-7:raise ValueError('source coordinate mismatch')
        forward=fetch('/search?format=jsonv2&limit=50&q='+urllib.parse.quote(c['name'])+'&viewbox=77.55,13.04,77.66,12.92&bounded=1',8080)
        if not any(x['osm_type']==c['osm_type'] and x['osm_id']==c['osm_id'] for x in forward):raise ValueError('forward source canary missing')
        results.append(dict(osm_id=c['osm_id'],name=c['name'],lon=c['lon'],lat=c['lat'],forward=True,lookup=True))
    print(json.dumps(dict(status='passed',canaries=results)))
else:raise ValueError('invalid native check')
