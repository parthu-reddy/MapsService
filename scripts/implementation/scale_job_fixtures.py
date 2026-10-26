"""Owned bounded larger fixtures; preserve the existing independent tile oracle."""
from pathlib import Path
import argparse
import copy
import json
import math
import xml.etree.ElementTree as ET

def main():
    import osmium
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--kind',choices=['tiles','search'],required=True);ap.add_argument('--places',type=int,default=12100);a=ap.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    path=a.output/'network.osm.pbf';root=Path(__file__).resolve().parents[2]
    if a.kind=='search':
        if not 2<=a.places<=20000:raise ValueError('bounded search places')
        side=math.ceil(math.sqrt(a.places));canaries=[]
        with osmium.SimpleWriter(str(path)) as w:
            w.add_node(osmium.osm.mutable.Node(id=1,location=(77.6,12.98),tags={'place':'town','name':'Batch Test Town'}))
            for i in range(a.places):
                lon,lat=(77580000+(i%side)*2000)/1000000,(12960000+(i//side)*2000)/1000000
                name='Batch Test Cafe '+str(i)
                w.add_node(osmium.osm.mutable.Node(id=i+2,location=(lon,lat),tags={'amenity':'cafe','name':name,'name:kn':'ಪರೀಕ್ಷೆ'}))
                if i in [0,a.places-1]:canaries.append(dict(query=name,osm_type='node',osm_id=i+2,lon=lon,lat=lat))
        oracle=dict(synthetic=True,elements=a.places+1,places=a.places,canaries=canaries,bytes=path.stat().st_size)
    else:
        source=ET.parse(root/'tests/fixtures/basemap/region.osm').getroot();entities={'node':[],'way':[],'relation':[]};copies=[]
        for row in range(4):
            for col in range(4):
                offset=(row*4+col)*100000;dx,dy=col*4,-row*4;mapping={}
                for elem in source:
                    item=copy.deepcopy(elem);old=int(item.attrib['id']);new=old+offset;item.attrib['id']=str(new);mapping['osm:'+item.tag+':'+str(new)]='osm:'+item.tag+':'+str(old)
                    if item.tag=='node':
                        lon,lat=float(item.attrib['lon']),float(item.attrib['lat']);y=(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2
                        item.attrib.update(lon=str(lon+dx*360/16384),lat=str(math.degrees(math.atan(math.sinh(math.pi*(1-2*(y+dy/16384)))))))
                    for nd in item.findall('nd'):nd.attrib['ref']=str(int(nd.attrib['ref'])+offset)
                    for member in item.findall('member'):member.attrib['ref']=str(int(member.attrib['ref'])+offset)
                    entities[item.tag].append(item)
                copies.append(dict(dx=dx,dy=dy,mapping=mapping))
        xml=ET.Element('osm',version='0.6',generator='MapsService-owned-larger-fixture')
        for kind in entities:
            for item in sorted(entities[kind],key=lambda x:int(x.attrib['id'])):xml.append(item)
        ET.ElementTree(xml).write(a.output/'network.osm',encoding='utf-8',xml_declaration=True)
        with osmium.SimpleWriter(str(path)) as writer:
            for item in osmium.FileProcessor(a.output/'network.osm'):writer.add(item)
        nodes=entities['node'];bounds=[min(float(n.attrib['lon']) for n in nodes)-.005,min(float(n.attrib['lat']) for n in nodes)-.005,max(float(n.attrib['lon']) for n in nodes)+.005,max(float(n.attrib['lat']) for n in nodes)+.005]
        oracle=dict(synthetic=True,elements=sum(map(len,entities.values())),copies=copies,bounds=bounds,bytes=path.stat().st_size)
    (a.output/'oracle.json').write_text(json.dumps(oracle,indent=2)+'\n');print(json.dumps({k:v for k,v in oracle.items() if k!='copies'}))

def verify_tiles(root,archive,out,call,name,oracle):
    import base64,gzip,io,sqlite3,sys
    tiles=[]
    with sqlite3.connect('file:'+str(archive.resolve())+'?mode=ro',uri=True) as db:
        if db.execute('PRAGMA integrity_check').fetchone()!=('ok',):raise ValueError('SQLite integrity')
        metadata=dict(db.execute('SELECT name,value FROM metadata'))
        for z,x,tms,raw in db.execute('SELECT zoom_level,tile_column,tile_row,tile_data FROM tiles ORDER BY zoom_level,tile_column,tile_row'):
            if len(tiles)>=4096 or not 0<=z<=14 or not(0<=x<2**z and 0<=tms<2**z):raise ValueError('larger tile inventory budget/address')
            if raw[:2]==b'\x1f\x8b':
                with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f:raw=f.read(262145)
            if len(raw)>262144:raise ValueError('unchanged per-tile budget')
            tiles.append(dict(z=z,x=x,y=2**z-1-tms,base64=base64.b64encode(raw).decode()))
    if len(tiles)<=29 or archive.stat().st_size>8<<20 or int(metadata['minzoom'])!=0 or int(metadata['maxzoom'])!=14:raise ValueError('larger output or unchanged archive/zoom limits')
    if list(map(float,metadata['bounds'].split(',')))!=[round(n,5) for n in oracle['bounds']]:raise ValueError('archive five-decimal bounds changed')
    path=out/(name+'-tiles.json');path.write_text(json.dumps(tiles)+'\n');raw,_=call('decode-'+name,['node',str(root/'scripts/basemap/decode.mjs'),str(path),str(root/'pipelines/basemap/schema.v1.json'),'128']);semantic=out/(name+'-semantic.json');semantic.write_text(raw);decoded=json.loads(raw)['tiles']
    sys.path.insert(0,str(root/'scripts/basemap'));from oracle import verify
    expected=json.loads((root/'tests/fixtures/basemap/oracle.json').read_text())
    for item in oracle['copies']:
        selected=[]
        for tile in decoded:
            layers={}
            for layer,features in tile['layers'].items():
                fs=[]
                for feature in features:
                    if ref:=item['mapping'].get(feature['properties']['feature_ref']):
                        f=copy.deepcopy(feature);f['properties']['feature_ref']=ref;f['properties']['osm_id']=ref.split(':')[-1];fs.append(f)
                if fs:layers[layer]=fs
            if layers:selected.append(dict(z=tile['z'],x=tile['x']-item['dx'] if tile['z']==14 else tile['x'],y=tile['y']-item['dy'] if tile['z']==14 else tile['y'],layers=layers))
        verify(selected,expected)
    return dict(tiles=len(tiles),bytes=archive.stat().st_size,independent_copies=len(oracle['copies']),semantic=semantic.name)

if __name__=='__main__':main()
