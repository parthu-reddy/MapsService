"""Independent small directed legality oracle. Coordinates/IDs are authored, not real roads."""
import json,xml.etree.ElementTree as ET
from pathlib import Path
MODES=['car','truck','bicycle','pedestrian']

def make(preference_oracles=None):
 root=ET.Element('osm',version='0.6',generator='MapsService-owned-profile-legality')
 canary=ET.fromstring(Path('experiments/P02/routing/fixtures/network.osm').read_bytes())
 for el in canary:
  if el.tag in ['node','way']:root.append(el)
 nid=1000;wid=1000;rid=5000;cases=[];cell=0
 def network(coords):
  nonlocal nid,cell
  x=77.65+(cell%5)*.04;y=12.95+(cell//5)*.04;cell+=1;nodes={}
  for key,(a,b) in coords.items():
   nid+=1;nodes[key]=(nid,round(x+a*.001,6),round(y+b*.001,6));ET.SubElement(root,'node',id=str(nid),version='1',lon=str(nodes[key][1]),lat=str(nodes[key][2]))
  return nodes
 def prohibition(case_id, way_id, forward=True):
  if preference_oracles is not None:preference_oracles.append(dict(case_id=case_id,way=way_id,forward=forward,factor=.1))
 def way(nodes,seq,**tags):
  nonlocal wid
  wid+=1;el=ET.SubElement(root,'way',id=str(wid),version='1')
  for key in seq:ET.SubElement(el,'nd',ref=str(nodes[key][0]))
  alltags={'highway':'residential','name':'owned-'+str(wid),'maxspeed':'30','surface':'asphalt'};alltags.update(tags)
  for k,v in alltags.items():ET.SubElement(el,'tag',k=k,v=str(v))
  return str(wid)
 def relation(a,v,b,restriction):
  nonlocal rid
  rid+=1;el=ET.SubElement(root,'relation',id=str(rid),version='1')
  for typ,ref,role in [('way',a,'from'),('node',v,'via'),('way',b,'to')]:ET.SubElement(el,'member',type=typ,ref=str(ref),role=role)
  for k,val in [('type','restriction'),('restriction',restriction)]:ET.SubElement(el,'tag',k=k,v=val)
 def point(n,key):return dict(lon=n[key][1],lat=n[key][2])
 def add(name,category,n,start,end,seq,profiles=MODES,options=None,no=False):
  for mode in profiles:
   opt=options or {};vehicle=dict(height_m=2.,width_m=2.,length_m=6.,weight_kg=5000.) if mode=='truck' else None
   case=dict(id=name+'-'+mode,category=category,profile=mode,locations=[point(n,start),point(n,end)],expected_walk=seq,expected_no_route=no,exclude_ferries=opt.get('exclude_ferries',False))
   if vehicle:case['vehicle']=vehicle
   cases.append(case)
 # Forward/reverse one-way; walking has a separately explicit directional exception.
 n=network(dict(A=(0,0),B=(5,0),C=(5,5),D=(0,5)))
 direct=way(n,'AB',oneway='yes');detour=way(n,'BCDA')
 add('oneway-forward','oneway',n,'A','B',[[direct,True]])
 add('oneway-reverse','oneway',n,'B','A',[[detour,True]],profiles=['car','truck','bicycle'])
 for mode in ['car','truck','bicycle']:prohibition('oneway-reverse-'+mode,direct,False)
 add('oneway-walk-reverse','oneway',n,'B','A',[[direct,False]],profiles=['pedestrian'])
 # Explicit bicycle contra-flow exception, kept separate from ordinary one-way.
 n=network(dict(A=(0,0),B=(5,0),C=(5,5),D=(0,5)))
 direct=way(n,'AB',oneway='yes',**{'oneway:bicycle':'no'});detour=way(n,'BCDA')
 add('contraflow','oneway',n,'B','A',[[direct,False]],profiles=['bicycle','pedestrian'])
 add('no-contraflow','oneway',n,'B','A',[[detour,True]],profiles=['car','truck'])
 for label,restriction in [('no-turn','no_left_turn'),('only-turn','only_straight_on')]:
  n=network(dict(A=(0,0),V=(4,0),B=(4,4),C=(8,0),D=(8,4)))
  a=way(n,'AV');b=way(n,'VB');c=way(n,'VC');d=way(n,'CDB')
  relation(a,n['V'][0],b if label=='no-turn' else c,restriction)
  add(label,'turns',n,'A','B',[[a,True],[c,True],[d,True]],profiles=['car','truck','bicycle'])
  add(label+'-walking','turns',n,'A','B',[[a,True],[b,True]],profiles=['pedestrian'])
 # Geometric crossing with distinct node IDs and no connection.
 n=network(dict(A=(0,3),B=(8,3),C=(4,0),D=(4,6)))
 upper=way(n,'AB',bridge='yes',layer='1');lower=way(n,'CD',layer='0')
 add('flyover-through','flyover',n,'A','B',[[upper,True]])
 add('flyover-ground','flyover',n,'C','D',[[lower,True]])
 add('flyover-no-phantom-turn','flyover',n,'A','D',[],no=True)
 # Divided carriageways: only the far turnaround joins the oppositely directed lanes.
 n=network(dict(A=(0,0),B=(8,0),C=(8,1),D=(0,1)))
 a=way(n,'AB',oneway='yes');b=way(n,'BC');c=way(n,'CD',oneway='yes');d=way(n,'DA',oneway='yes')
 add('carriageway-forward','carriageway',n,'A','D',[[a,True],[b,True],[c,True]],profiles=['car','truck','bicycle'])
 add('carriageway-reverse','carriageway',n,'D','A',[[d,True]])
 add('carriageway-walk','carriageway',n,'A','D',[[d,False]],profiles=['pedestrian'])
 # Through access restrictions have an explicit legal alternate.
 for access in ['no','private','destination']:
  n=network(dict(A=(0,0),B=(2,0),C=(6,0),D=(8,0),E=(2,8),F=(6,8)))
  a=way(n,'AB');restricted=way(n,'BC',access=access);b=way(n,'CD');alt=way(n,'BEFC')
  add('access-'+access,'access',n,'A','D',[[a,True],[alt,True],[b,True]])
  for mode in MODES:prohibition('access-'+access+'-'+mode,restricted)
  if access in ['private','destination']:
   for c in cases[-4:]:
    if c['profile'] in ['bicycle','pedestrian']:c['expected_access_rejection']=True;c['expected_walk']=[]
  if access=='destination':add('destination-endpoint','access',n,'B','C',[[restricted,True]])
 # Mode-specific dedicated paths plus neutral approach/exit edges.
 for label,tags,allowed in [('foot',dict(highway='footway',foot='designated',bicycle='no',motor_vehicle='no'),['pedestrian']),('cycle',dict(highway='cycleway',bicycle='designated',foot='no',motor_vehicle='no'),['bicycle']),('motorway',dict(highway='motorway',oneway='yes',foot='no',bicycle='no'),['car','truck'])]:
  n=network(dict(A=(0,0),B=(2,0),C=(6,0),D=(8,0),E=(2,8),F=(6,8)))
  a=way(n,'AB');middle=way(n,'BC',**tags);b=way(n,'CD');alt=way(n,'BEFC')
  add(label+'-allowed','mode_access',n,'A','D',[[a,True],[middle,True],[b,True]],profiles=allowed)
  add(label+'-denied','mode_access',n,'A','D',[[a,True],[alt,True],[b,True]],profiles=[m for m in MODES if m not in allowed])
  for mode in MODES:
   if mode not in allowed:prohibition(label+'-denied-'+mode,middle)
 n=network(dict(A=(0,0),B=(2,0),C=(6,0),D=(8,0)))
 a=way(n,'AB');middle=way(n,'BC',bicycle='dismount');b=way(n,'CD')
 add('dismount','dismount',n,'A','D',[[a,True],[middle,True],[b,True]],profiles=['bicycle','pedestrian'])
 # Limits use explicit SI at 0.01 m / 10 kg below/equal/above. Engine tags store
 # centimetres/hundredths of a tonne, so the oracle does not assume sub-tag precision.
 for dim,tag,limit,delta in [('height_m','maxheight',3.,.01),('width_m','maxwidth',2.5,.01),('length_m','maxlength',8.,.01),('weight_kg','maxweight',10000.,10.)]:
  n=network(dict(A=(0,0),B=(2,0),C=(6,0),D=(8,0),E=(2,8),F=(6,8)))
  a=way(n,'AB');middle=way(n,'BC',**{tag:limit/1000 if dim=='weight_kg' else limit});b=way(n,'CD');alt=way(n,'BEFC')
  for delta_name,value in [('below',limit-delta),('equal',limit),('above',limit+delta)]:
   add(dim+'-'+delta_name,'truck_dimensions',n,'A','D',[[a,True],[alt if delta_name=='above' else middle,True],[b,True]],profiles=['truck'])
   cases[-1]['vehicle'][dim]=value
   if delta_name=='above':prohibition(dim+'-above-truck',middle)
 # Ferry exclusion is a hard option, never use_ferry=0 as an alleged prohibition.
 n=network(dict(A=(0,0),B=(2,0),C=(8,0),D=(10,0),E=(2,12),F=(8,12)))
 a=way(n,'AB');ferry=way(n,'BC',route='ferry',highway='service',motor_vehicle='yes',foot='yes',bicycle='yes',duration='00:01');b=way(n,'CD');alt=way(n,'BEFC')
 add('ferry-permitted','ferry',n,'A','D',[[a,True],[ferry,True],[b,True]])
 add('ferry-excluded','ferry',n,'A','D',[[a,True],[alt,True],[b,True]],options={'exclude_ferries':True})
 return ET.tostring(root,encoding='utf-8',xml_declaration=True),dict(version='profile-corpus-v1',synthetic=True,cases=cases)
