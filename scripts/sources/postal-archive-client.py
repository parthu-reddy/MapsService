import base64,json,math,sys,time,urllib.request
base=sys.argv[1]
def fetch(path):
 with urllib.request.urlopen(base+path,timeout=10) as response:
  body=response.read(2_000_001)
  if len(body)>2_000_000:raise ValueError('Tile response cap exceeded')
  return response.status,body
for i in range(40):
 try:_,catalog=fetch('/catalog');break
 except OSError:time.sleep(.5)
else:raise RuntimeError('Martin readiness failed')
_,metadata=fetch('/postal');z=10;x=int((77.594+180)/360*2**z);y=int((1-math.asinh(math.tan(math.radians(12.972)))/math.pi)/2*2**z)
code,tile=fetch('/postal/'+str(z)+'/'+str(x)+'/'+str(y));assert code==200 and tile
print(json.dumps({'catalog':json.loads(catalog),'tilejson':json.loads(metadata),'tile':{'status':code,'z':z,'x':x,'y':y,'bytes':len(tile),'base64':base64.b64encode(tile).decode()}}))
