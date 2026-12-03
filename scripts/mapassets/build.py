#!/usr/bin/env python3
"""Build an inactive, bounded, reproducible local map asset bundle; no downloads."""
from pathlib import Path
import hashlib
import json
import struct
import zlib

ROOT = Path(__file__).resolve().parents[2]
FONTS = ROOT / 'experiments/P02/cartographic/fonts'
GLYPHS = ROOT / 'evidence/P02/cartographic-preview/20261019T122436.003801Z'
STACK = ['Noto Sans Regular', 'Noto Sans Devanagari Regular', 'Noto Sans Kannada Regular']

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def sprite(scale):
    """Original POI ring artwork, RGBA PNG, with a transparent background."""
    size = 24 * scale
    raw = bytearray()
    for y in range(size):
        raw.append(0)
        for x in range(size):
            radius = ((x+.5-size/2)**2 + (y+.5-size/2)**2)**.5/scale
            color = (255,255,255,255) if radius < 10 else (0,0,0,0)
            if radius < 7: color = (27,107,137,255)
            if radius < 3: color = (255,255,255,255)
            raw.extend(color)
    def chunk(kind, body):
        return struct.pack('>I',len(body))+kind+body+struct.pack('>I',zlib.crc32(kind+body)&0xffffffff)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',size,size,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(bytes(raw),9))+chunk(b'IEND',b'')

# H6, 3 Dec 2026: the OSM India extract is the one real source the deployment may serve (internal/mapsource).
OSM_ATTRIBUTION = '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap contributors</a> · ODbL 1.0'
OSM_ATTRIBUTION_TEXT = '© OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright'

def national_layers(layers, dark):
    """The country-scale display of the shared layers: roads and boundaries split by class and zoom so a 41M-road
    basemap stays legible and light at India scale. Ported from apps/web/src/countryStyle.ts (the local preview's
    client-side adaptation); that file stays for the loopback preview."""
    out = []
    for layer in layers:
        copy = json.loads(json.dumps(layer))
        if layer['id'] == 'roads':
            for id, minzoom, width, classes in [('major',5,4,['motorway','trunk']),('primary',7,3,['primary','motorway_link','trunk_link','primary_link']),
                    ('secondary',9,2.5,['secondary','secondary_link']),('tertiary',10,2,['tertiary','tertiary_link']),
                    ('local',12,1.1,['residential','unclassified','service','living_street']),('paths',14,.6,['path','track','footway','cycleway','pedestrian'])]:
                quiet = id in ('local','paths')
                out.append({**json.loads(json.dumps(layer)),'id':'roads-'+id,'minzoom':minzoom,'filter':['in',['get','class'],['literal',classes]],
                            'paint':{'line-color':('#77818c' if dark else '#ffffff') if quiet else ('#c9a265' if dark else '#e0bc79'),
                                     'line-width':['interpolate',['linear'],['zoom'],5,.4,14,width,22,width*4]}})
        elif layer['id'] == 'boundaries':
            for id, minzoom, levels in [('country',4,['2']),('state',5,['3','4']),('district',8,['5','6']),('local',11,['7','8','9','10'])]:
                out.append({**copy,'id':'boundaries-'+id,'minzoom':minzoom,'filter':['all',['==',['get','class'],'administrative'],['in',['get','admin_level'],['literal',levels]]]})
        elif layer['id'] == 'place-labels':
            copy['layout'] = {**copy['layout'],'text-field':['coalesce',['get','name:en'],['get','name'],''],'text-size':13,'text-offset':[0,0]}
            out.append(copy)
        elif layer['id'] == 'road-labels':
            copy.update(minzoom=14); copy['layout'] = {**copy['layout'],'text-size':12,'symbol-spacing':400}
            out.append(copy)
        elif layer['id'] == 'pois':
            copy.update(minzoom=15,filter=['any',['has','name'],['has','name:en']])
            copy['layout'] = {**copy['layout'],'text-field':['coalesce',['get','name:en'],['get','name'],''],'text-size':12,'icon-size':.65}
            out.append(copy)
        elif layer['id'] == 'buildings':
            copy['paint'] = {'fill-color':'#49515b' if dark else '#dfd6c8','fill-outline-color':'#64717b' if dark else '#c9bead'}
            out.append(copy)
        else:
            out.append(copy)
    return out

def build(out, source_sha256=None):
    """The bundle of owned synthetic fixtures, or (source_sha256 given) the display of the admitted OSM India basemap."""
    real = source_sha256 is not None
    out.mkdir(parents=True, exist_ok=False)
    files = {}
    def write(name, body, mime):
        p=out/name; p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(body)
        files[name]={'sha256':sha(p),'content_type':mime}
    def js(name, value): write(name,(json.dumps(value,indent=2,ensure_ascii=False)+'\n').encode(),'application/json')
    lock=json.loads((FONTS/'font-lock.json').read_text())
    for row in lock['files']:
        p=FONTS/row['file']
        if sha(p)!=row['sha256']: raise ValueError('Changed pinned font '+row['file'])
        write('fonts/'+p.name,p.read_bytes(),'font/ttf' if p.suffix=='.ttf' else 'text/plain; charset=utf-8')
    js('fonts/font-lock.json',lock)
    prior=json.loads((GLYPHS/'report.json').read_text())
    for start in [0,2304,3072]:
        name='glyph-'+str(start)+'.bin';p=GLYPHS/name
        if sha(p)!=prior['artifacts_sha256'][name]:raise ValueError('Changed native glyph generation')
        write(f'glyphs/{start}-{start+255}.pbf',p.read_bytes(),'application/x-protobuf')
    for scale in [1,2]:
        suffix='' if scale==1 else '@2x'
        write('sprites/poi'+suffix+'.png',sprite(scale),'image/png')
        js('sprites/poi'+suffix+'.json',{'poi':{'width':24*scale,'height':24*scale,'x':0,'y':0,'pixelRatio':scale}})
    write('schema.json',(ROOT/'pipelines/basemap/schema.v1.json').read_bytes(),'application/json')
    attribution = OSM_ATTRIBUTION if real else 'MapsService self-authored synthetic fixture; no actual India coverage'
    js('capabilities.json',{'streets':True,'dark':True,'terrain':False,'hillshade':False,'satellite':False,'hybrid':False,'reason':'No admitted DEM or imagery release','scripts':['Latin','Devanagari (Hindi)','Kannada'],'scope':('OpenStreetMap India basemap only; postal, coverage, political and elevation data are not part of it. Other scripts and language-wide shaping acceptance remain open.' if real else 'Reviewed tiny fixtures only; other scripts and language-wide shaping acceptance remain open.')})
    write('ATTRIBUTION.txt',((OSM_ATTRIBUTION_TEXT+'\nMap data: OpenStreetMap, available under the Open Database Licence 1.0 (https://opendatacommons.org/licenses/odbl/1-0/).' if real else attribution)+'\nFonts: unmodified Noto fonts, SIL Open Font License 1.1; see fonts/OFL.txt and font-lock.json.\nSprites and styles: original MapsService artwork.\n').encode(),'text/plain; charset=utf-8')
    for theme in ['streets','dark']:
        dark=theme=='dark'
        bg,land,water,building,road,border,text,halo=('#14232e','#203b39','#184d68','#48586c','#edbe69','#a6b0c3','#f4f7fc','#14232e') if dark else ('#f5f2e9','#dbe8cc','#a8d5e8','#d4c7b7','#b16b29','#687688','#1d3446','#ffffff')
        def layer(id,kind,source,paint,**kw):return {'id':id,'type':kind,'source':'basemap','source-layer':source,'paint':paint,**kw}
        font={'text-font':STACK,'text-size':16,'text-max-width':16}
        layers=[{'id':'background','type':'background','paint':{'background-color':bg}},
            layer('land','fill','land',{'fill-color':land}),layer('water','fill','water',{'fill-color':water}),
            layer('buildings','fill','buildings',{'fill-color':building,'fill-outline-color':border},minzoom=13),
            layer('boundaries','line','boundaries',{'line-color':border,'line-width':1.5,'line-dasharray':[4,2]}),
            layer('roads','line','roads',{'line-color':road,'line-width':['interpolate',['linear'],['zoom'],4,1,14,4,22,12]}),
            layer('road-labels','symbol','roads',{'text-color':text,'text-halo-color':halo,'text-halo-width':2},minzoom=12,layout={**font,'symbol-placement':'line','text-field':['coalesce',['get','name:en'],['get','name'],'']}),
            layer('place-labels','symbol','labels',{'text-color':text,'text-halo-color':halo,'text-halo-width':2},layout={**font,'text-anchor':'bottom','text-offset':[0,-2],'text-variable-anchor':['bottom','top','left','right'],'text-field':['format',['coalesce',['get','name'],''],{},['case',['has','name:hi'],['concat','\n',['get','name:hi']],''],{},['case',['has','name:kn'],['concat','\n',['get','name:kn']],''],{}]}),
            layer('pois','symbol','pois',{'text-color':text,'text-halo-color':halo,'text-halo-width':2},minzoom=12,layout={**font,'icon-image':'poi','text-field':['coalesce',['get','name'],'Unnamed POI'],'text-offset':[0,1.5],'text-anchor':'top','text-size':13})]
        if real: layers=national_layers(layers,dark)
        js('styles/'+theme+'.json',{'version':8,'name':'MapsService '+theme,'metadata':{'schema_id':'maps-basemap-v1','synthetic':not real,'supported_scripts':['Latin','Devanagari','Kannada']},'glyphs':'{{ASSETS}}/glyphs/{fontstack}/{range}.pbf','font-faces':{
            STACK[1]:[{'url':'{{ASSETS}}/fonts/NotoSansDevanagari-Regular.ttf','unicode-range':['U+0900-097F']}],
            STACK[2]:[{'url':'{{ASSETS}}/fonts/NotoSansKannada-Regular.ttf','unicode-range':['U+0C80-0CFF']}]},
            'sprite':'{{ASSETS}}/sprites/poi','sources':{'basemap':{'type':'vector','url':'{{TILEJSON}}','promoteId':'feature_ref','attribution':attribution}},'layers':layers})
    manifest={'version':1,'synthetic':not real,'production_admitted':real,**({'source_sha256':source_sha256} if real else {}),'schema_sha256':sha(ROOT/'pipelines/basemap/schema.v1.json'),'files':files}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
    return manifest

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('output',type=Path);ap.add_argument('--osm-india-source-sha256',help='build the admitted OSM India display bundle for this source hash');a=ap.parse_args();build(a.output.resolve(),a.osm_india_source_sha256);print(sha(a.output/'manifest.json'))
