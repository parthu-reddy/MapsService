#!/usr/bin/env python3
"""Independent pinned libosmium regional workload and retained actual subset."""
from pathlib import Path
import argparse
import hashlib
import importlib.metadata
import json
import osmium

ROOT = Path(__file__).resolve().parents[2]
PARENT = ROOT / '.tools/P01/20261019T090525.437721Z/fixture.osm.pbf'
PARENT_SHA = '7a2c45015b547236a8a1ef0ca82e9018e4792cc278b0c12c1b5c3cc424ac94bf'

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(65536),b''): h.update(b)
    return h.hexdigest()

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();out=a.output
    if importlib.metadata.version('osmium')!='4.3.2' or sha(PARENT)!=PARENT_SHA:raise ValueError('source/converter drift')
    out.mkdir(parents=True,exist_ok=True)
    base=9007199254740993; nodes=80000;ways=40000
    with osmium.SimpleWriter(str(out/'regional.osm.pbf')) as w:
        for i in range(nodes):
            w.add_node(osmium.osm.mutable.Node(id=base+i,location=(77+(i//1000)/1e7,12+(i%1000)/1e7),tags={'name':hashlib.sha256(str(i).encode()).hexdigest(),'name:kn':'ಪ್ರಾದೇಶಿಕ'}))
        for i in range(ways):
            w.add_way(osmium.osm.mutable.Way(id=i+1,nodes=[base+2*i,base+2*i+1],tags={'highway':'service','bridge':'yes' if i%2 else 'no','layer':str(i%2)}))
        w.add_relation(osmium.osm.mutable.Relation(id=1,members=[('r',2,''),('w',1,'from')],tags={'type':'collection'}))
        w.add_relation(osmium.osm.mutable.Relation(id=2,members=[('r',1,''),('n',base,'via')],tags={'type':'collection'}))
    # This exact small road is already independently checked by the bounded
    # native suite; preserve its original parent rather than claiming admission.
    road=None
    for item in osmium.FileProcessor(PARENT):
        if item.is_way() and item.id==36851759:road=dict(id=item.id,nodes=[n.ref for n in item.nodes],tags=dict(item.tags))
    if road is None:raise ValueError('actual road missing')
    actual={}
    for item in osmium.FileProcessor(PARENT):
        if item.is_node() and item.id in road['nodes']:actual[item.id]=dict(id=item.id,location=(item.location.lon,item.location.lat),tags=dict(item.tags))
    if len(actual)!=len(set(road['nodes'])):raise ValueError('actual source incomplete')
    with osmium.SimpleWriter(str(out/'actual.osm.pbf')) as w:
        for item in sorted(actual.values(),key=lambda n:n['id']):w.add_node(osmium.osm.mutable.Node(**item))
        w.add_way(osmium.osm.mutable.Way(**road))
    for name,synthetic in [('regional',True),('actual',False)]:
        p=out/(name+'.osm.pbf');h=sha(p);uri='data/originals/sha256/'+h[:2]+'/'+h+'/original';dest=out/uri;dest.parent.mkdir(parents=True);dest.write_bytes(p.read_bytes())
        manifest=dict(schema_version=1,source_id='stream-'+name,record_kind='original' if synthetic else 'derived',sha256=h,bytes=p.stat().st_size,original_object_uri=uri if synthetic else None,crs_declared='EPSG:4326',synthetic=synthetic,acquisition_status='acquired',availability_gate='passed')
        if not synthetic:
            manifest.update(derived_object_uri=uri,parent_sha256=PARENT_SHA)
            parent=out/('data/originals/sha256/'+PARENT_SHA[:2]+'/'+PARENT_SHA+'/original');parent.parent.mkdir(parents=True,exist_ok=True);parent.write_bytes(PARENT.read_bytes())
        (out/(name+'-manifest.json')).write_text(json.dumps(manifest,indent=2)+'\n')
    if (out/'regional.osm.pbf').stat().st_size<=1048576:raise ValueError('workload does not exceed previous byte limit')
    oracle=dict(status='passed',converter='osmium==4.3.2',regional_elements=nodes+ways+2,regional_references=ways*2+4,actual_elements=len(actual)+1,actual_references=len(road['nodes']),parent_sha256=PARENT_SHA,actual_coordinates=[list(actual[n]['location']) for n in road['nodes']],regional_bytes=(out/'regional.osm.pbf').stat().st_size)
    (out/'oracle.json').write_text(json.dumps(oracle,indent=2)+'\n');print(json.dumps(oracle))

if __name__=='__main__':main()
