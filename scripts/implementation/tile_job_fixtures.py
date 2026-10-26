"""Archive extraction for the shared native-job fixture, using the basemap oracle."""
import base64
import gzip
import io
import json
import sqlite3
import sys

def verify(root, archive, out, call, name):
    tiles=[]
    with sqlite3.connect('file:'+str(archive.resolve())+'?mode=ro',uri=True) as db:
        if db.execute('PRAGMA integrity_check').fetchone()!=('ok',):
            raise ValueError('SQLite integrity')
        metadata=dict(db.execute('SELECT name,value FROM metadata'))
        for z,x,tms,raw in db.execute('SELECT zoom_level,tile_column,tile_row,tile_data FROM tiles ORDER BY zoom_level,tile_column,tile_row'):
            if len(tiles)>=256 or not 0<=z<=14 or not(0<=x<2**z and 0<=tms<2**z):
                raise ValueError('tile inventory budget/address')
            if raw[:2]==b'\x1f\x8b':
                with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f: decoded=f.read(262145)
            else: decoded=raw
            if len(decoded)>262144: raise ValueError('uncompressed tile budget')
            tiles.append(dict(z=z,x=x,y=2**z-1-tms,base64=base64.b64encode(decoded).decode()))
    if not tiles or archive.stat().st_size>8<<20 or int(metadata['minzoom'])!=0 or int(metadata['maxzoom'])!=14 or list(map(float,metadata['bounds'].split(',')))!=[77.58,12.96,77.62,13.0]:
        raise ValueError('archive count/bounds/zoom/size')
    path=out/(name+'-tiles.json');path.write_text(json.dumps(tiles)+'\n')
    raw,_=call('decode-'+name,['node',str(root/'scripts/basemap/decode.mjs'),str(path),str(root/'pipelines/basemap/schema.v1.json'),'128'])
    semantic=out/(name+'-semantic.json');semantic.write_text(raw)
    sys.path.insert(0,str(root/'scripts/basemap'))
    from oracle import verify as oracle
    geometry=oracle(json.loads(raw)['tiles'],json.loads((root/'tests/fixtures/basemap/oracle.json').read_text()))
    return dict(tiles=len(tiles),bytes=archive.stat().st_size,geometry_oracles=geometry,semantic=semantic.name)
