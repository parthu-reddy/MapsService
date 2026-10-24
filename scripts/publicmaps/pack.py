#!/usr/bin/env python3
"""Pack at most 256 verified synthetic MBTiles into a tiny PMTiles v3 fixture.

Source-engineering helper, not a general-purpose archive writer. No leaves,
deduplication, large-source support, publication or activation. Martin independently
reads every resulting tile during the native inventory.
"""
import gzip
import hashlib
import json
from pathlib import Path
import sqlite3
import struct

def sha(data): return hashlib.sha256(data).hexdigest()
def varint(n):
    out=bytearray()
    while n>127:out.append((n&127)|128);n>>=7
    out.append(n);return out

def tile_id(z,x,y):
    distance=0;s=1<<(z-1) if z else 0
    while s:
        rx=int(bool(x&s));ry=int(bool(y&s));distance+=s*s*((3*rx)^ry)
        if not ry:
            if rx:x=s-1-x;y=s-1-y
            x,y=y,x
        s>>=1
    return ((1<<(2*z))-1)//3+distance

def pack(archive,schema,out):
    out.mkdir(parents=True,exist_ok=False)
    with sqlite3.connect('file:'+str(archive)+'?mode=ro',uri=True) as db:
        meta=dict(db.execute('SELECT name,value FROM metadata'))
        tiles=[(z,x,(1<<z)-1-y,bytes(data)) for z,x,y,data in db.execute('SELECT zoom_level,tile_column,tile_row,tile_data FROM tiles')]
    if not 0<len(tiles)<=256 or archive.stat().st_size>8<<20:raise ValueError('tiny archive required')
    tiles.sort(key=lambda t:tile_id(*t[:3]))
    ids=[tile_id(*t[:3]) for t in tiles];root=varint(len(tiles));prev=0
    for n in ids:root+=varint(n-prev);prev=n
    for t in tiles:root+=varint(1)
    for t in tiles:root+=varint(len(t[3]))
    # Offset zero is represented as 1; zero thereafter means contiguous.
    root+=varint(1)
    for t in tiles[1:]:root+=varint(0)
    if 127+len(root)>16384:raise ValueError('single-root budget')
    tj={'minzoom':int(meta['minzoom']),'maxzoom':int(meta['maxzoom']),'bounds':list(map(float,meta['bounds'].split(','))),
        'vector_layers':json.loads(meta['json'])['vector_layers']}
    metadata=json.dumps(tj,separators=(',',':')).encode();data=b''.join(t[3] for t in tiles)
    head=bytearray(127);head[:8]=b'PMTiles\x03'
    for offset,value in [(8,127),(16,len(root)),(24,127+len(root)),(32,len(metadata)),(40,127+len(root)+len(metadata)),(48,0),(56,127+len(root)+len(metadata)),(64,len(data)),(72,len(tiles)),(80,len(tiles)),(88,len(tiles))]:struct.pack_into('<Q',head,offset,value)
    head[96:102]=bytes([1,1,2,1,tj['minzoom'],tj['maxzoom']])
    bounds=tj['bounds']
    for off,n in zip([102,106,110,114],bounds):struct.pack_into('<i',head,off,round(n*10000000))
    head[118]=14;struct.pack_into('<ii',head,119,round((bounds[0]+bounds[2])*5000000),round((bounds[1]+bounds[3])*5000000))
    pmtiles=bytes(head)+root+metadata+data
    (out/'basemap.pmtiles').write_bytes(pmtiles);(out/'basemap.mbtiles').write_bytes(archive.read_bytes());(out/'schema.json').write_bytes(schema.read_bytes())
    manifest=dict(version=1,synthetic=True,production_admitted=False,archive_sha256=sha(pmtiles),mbtiles_sha256=sha(archive.read_bytes()),schema_sha256=sha(schema.read_bytes()),tilejson=tj,
        tiles=[dict(z=z,x=x,y=y,sha256=sha(gzip.decompress(blob))) for z,x,y,blob in sorted(tiles)])
    raw=(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n').encode();(out/'manifest.json').write_bytes(raw)
    return sha(raw),tiles
