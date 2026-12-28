#!/usr/bin/env python3
"""Build an inactive, bounded, reproducible local map asset bundle; no downloads."""
from pathlib import Path
import hashlib
import json
import struct
import zlib
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import glyphs  # noqa: E402
import icons  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SCHEMAS = {True: ROOT / 'pipelines/national-basemap/schema.v1.json', False: ROOT / 'pipelines/basemap/schema.v1.json'}  # by `real`
FONTS = ROOT / 'experiments/P02/cartographic/fonts'
STACK = glyphs.STACK
# As a person calls them, for the bundle's own description.
SCRIPT_NAMES = ['Latin', *({'Devanagari': 'Devanagari (Hindi, Marathi)', 'Oriya': 'Odia'}.get(s, s) for s in glyphs.SCRIPTS)]

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

# The map's look ("calm streets", LiquidGlassMapsUX phase 8): every colour, width and size a style may use, by name.
# national_layers makes the national bundle's styles of them; scripts/testing/map_style.py judges those, and
# scripts/mapassets/samples.mjs photographs them on real tiles. Hold a change to both. Roads and fills stay muted, and away from the Maps accent, so a route is always the strongest line.
PALETTE = {
    'streets': {
        'land': '#f7f5f0', 'built': '#f0eee9', 'park': '#dae7d3', 'field': '#eceee0', 'sand': '#f2ebd9', 'water': '#bcd8e6',
        'building': '#ebe8e1', 'building-line': '#fbf9f5', 'boundary': '#9b95a3',
        'road-major': '#f3dba9', 'road-major-casing': '#dcc08a', 'road-primary': '#faecca', 'road-primary-casing': '#e2d0a4',
        'road-minor': '#ffffff', 'road-minor-casing': '#dcd8cf',
        'label-place': '#27303a', 'label-area': '#4a515c', 'label-road': '#4a515c', 'label-poi': '#414a56', 'halo': '#f7f5f0',
        'shadow': 'rgba(138, 130, 118, .34)', 'water-depth': 'rgba(140, 184, 210, .5)', 'water-shine': 'rgba(240, 248, 252, .9)',
        'park-shine': 'rgba(238, 245, 230, .9)', 'road-major-shine': '#fbedcb', 'road-primary-shine': '#fff7e4'},
    'dark': {
        'land': '#141a21', 'built': '#19212a', 'park': '#1d2e2b', 'field': '#1a2424', 'sand': '#262620', 'water': '#1d384c',
        'building': '#26303c', 'building-line': '#36424f', 'boundary': '#767d8a',
        'road-major': '#696252', 'road-major-casing': '#35322b', 'road-primary': '#524f47', 'road-primary-casing': '#2c2b28',
        'road-minor': '#37424f', 'road-minor-casing': '#10151b',
        'label-place': '#d9dee5', 'label-area': '#b2bbc6', 'label-road': '#b2bbc6', 'label-poi': '#c2cad3', 'halo': '#141a21',
        'shadow': 'rgba(6, 9, 13, .7)', 'water-depth': 'rgba(13, 30, 46, .6)', 'water-shine': 'rgba(74, 118, 150, .7)',
        'park-shine': 'rgba(52, 78, 70, .8)', 'road-major-shine': '#6d6655', 'road-primary-shine': '#5d5a51'},
}
# What a polygon of the tiles' land layer is painted as. A class not listed stays plain land.
LAND_CLASSES = {
    'built': ['landuse:residential', 'landuse:commercial', 'landuse:retail', 'landuse:industrial', 'landuse:railway',
              'landuse:garages', 'landuse:education', 'landuse:institutional', 'landuse:hospital', 'landuse:construction',
              'landuse:military', 'landuse:religious'],
    'park': ['landuse:grass', 'landuse:forest', 'landuse:recreation_ground', 'landuse:village_green', 'landuse:meadow',
             'landuse:cemetery', 'natural:wood', 'natural:grassland', 'natural:scrub', 'natural:heath'],
    'field': ['landuse:farmland', 'landuse:orchard', 'landuse:vineyard', 'landuse:plant_nursery', 'landuse:farmyard',
              'landuse:greenfield'],
    'sand': ['natural:sand'],
}
# Widest class first; drawn in reverse, so a motorway crosses above a lane. `width` is {zoom: px}, joined by an
# exponential curve of base WIDTH_BASE. A casing adds `casing` px to each side from zoom `casing_from`.
WIDTH_BASE = 1.4
ROADS = [
    dict(id='major', colour='road-major', minzoom=5, casing_from=11, casing=.6, classes=['motorway', 'trunk'],
         width={5: .6, 8: 1.3, 11: 2.6, 14: 5.5, 17: 16, 20: 44}),
    dict(id='primary', colour='road-primary', minzoom=7, casing_from=14, casing=.8,
         classes=['primary', 'motorway_link', 'trunk_link', 'primary_link'],
         width={7: .5, 9: 1, 11: 2, 14: 4.5, 17: 13, 20: 36}),
    dict(id='secondary', colour='road-minor', minzoom=9, casing_from=14, casing=.8, classes=['secondary', 'secondary_link'],
         width={9: .5, 11: 1.3, 14: 3.6, 17: 11, 20: 32}),
    dict(id='tertiary', colour='road-minor', minzoom=10, casing_from=14, casing=.7, classes=['tertiary', 'tertiary_link'],
         width={10: .5, 12: 1.1, 14: 2.8, 17: 9, 20: 27}),
    dict(id='local', colour='road-minor', minzoom=12, casing_from=14, casing=.6,
         classes=['residential', 'unclassified', 'service', 'living_street'], width={12: .4, 14: 1.3, 17: 6.5, 20: 21}),
    dict(id='paths', colour='road-minor', minzoom=14, casing_from=14, casing=.5,
         classes=['path', 'track', 'footway', 'cycleway', 'pedestrian'], width={14: .4, 17: 1.8, 20: 6}),
]
# Depth, as if lit from above like the glass controls: what stands up casts `shadow`, what lies low has a deep edge, and
# a `shine` runs along lit edges. It is drawn, not measured: the tiles carry no heights.
SHADOW = {'offset': {14: .5, 17: 2.5, 20: 7}, 'road': 1.6, 'from': 11}  # px down and right; px of softness past a road's edge
SHINE = {'from': 12, 'width': .42}  # of the road's own width
EDGE = {9: .8, 14: 5, 17: 12}  # px the shade of a shore reaches into the water
BUILDINGS_FROM = 15  # a dense city's outlines crowd the streets below this zoom
# The label hierarchy, strongest first: a label that meets a stronger one gives way. `size` and `padding` (the clear
# space a label keeps around itself) are {zoom: px}. `spaced` sets it in spaced capitals, so a state never reads as a city.
HALO_WIDTH = 1.5
LABELS = [
    dict(id='states', source='labels', colour='label-area', minzoom=0, maxzoom=9, classes=['continent', 'country', 'state'], spaced=.12,
         size={4: 10, 8: 13}, padding={4: 6}),
    dict(id='places', source='labels', colour='label-place', minzoom=0, classes=['city', 'town'],
         size={4: 11, 8: 13, 12: 16, 16: 18}, padding={4: 10, 14: 10, 16: 4}),
    dict(id='areas', source='labels', colour='label-area', minzoom=10, classes=['village', 'hamlet', 'locality'],
         size={10: 11, 14: 12.5, 17: 14}, padding={10: 12, 14: 12, 16: 4}),
    dict(id='major-roads', source='roads', colour='label-road', minzoom=12,
         classes=['motorway', 'trunk', 'primary', 'secondary'], size={12: 10.5, 14: 11.5, 17: 13}, padding={12: 12, 16: 4}),
    dict(id='pois', source='pois', colour='label-poi', minzoom=15, classes=None, size={15: 11, 17: 12}, padding={15: 8, 17: 3}),
    dict(id='minor-roads', source='roads', colour='label-road', minzoom=15,
         classes=['tertiary', 'residential', 'unclassified', 'living_street', 'pedestrian'], size={15: 10.5, 17: 12},
         padding={15: 8, 17: 3}),
]

def sprite(scale):
    """(PNG, index) of the place icons at one pixel ratio: original artwork, described in scripts/mapassets/icons.py."""
    width, height, raw, index = icons.sheet(scale)
    def chunk(kind, body):
        return struct.pack('>I',len(body))+kind+body+struct.pack('>I',zlib.crc32(kind+body)&0xffffffff)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(raw,9))+chunk(b'IEND',b''), index

# H6, 3 Dec 2026: the OSM India extract is the one real source the deployment may serve (internal/mapsource).
OSM_ATTRIBUTION = '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap contributors</a> · ODbL 1.0'
OSM_ATTRIBUTION_TEXT = '© OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright'

NAME = ['coalesce', ['get', 'name:en'], ['get', 'name'], '']
# From LOCAL_FROM a second line gives the name in the local script. The tiles do not say which language is local, and a
# large city has a name in ten, so a regional name counts only when it is the one there is; then Hindi, then `name` itself
# where it differs from the first line. `name:ur` needs right-to-left shaping and is left out.
LOCAL_FROM = 14
ROAD_BEND = 20  # degrees a road label may turn within a letter or two, once it can have two lines
REGIONAL = ['kn', 'ta', 'te', 'bn', 'mr', 'gu', 'pa', 'ml', 'or']
_REGIONAL_COUNT = ['+', *[['case', ['has', f'name:{code}'], 1, 0] for code in REGIONAL]]
LOCAL_NAME = ['to-string', ['case', ['==', _REGIONAL_COUNT, 1], ['coalesce', *[['get', f'name:{code}'] for code in REGIONAL]],
                            ['all', ['==', _REGIONAL_COUNT, 0], ['has', 'name:hi']], ['get', 'name:hi'],
                            ['get', 'name']]]
TWO_LINES = ['step', ['zoom'], NAME, LOCAL_FROM,
             ['concat', NAME, ['case', ['any', ['==', LOCAL_NAME, ''], ['==', LOCAL_NAME, ['to-string', NAME]]], '',
                               ['concat', '\n', LOCAL_NAME]]]]
CLASS = ['get', 'class']


def ramp(stops, base=1, more=0):
    """{zoom: number} as a zoom curve, each number raised by `more`."""
    return ['interpolate', ['exponential', base] if base != 1 else ['linear'], ['zoom'],
            *[v for zoom, value in stops.items() for v in (zoom, round(value + more, 2))]]


def half(stops):
    return {zoom: value / 2 for zoom, value in stops.items()}


def national_layers(theme):
    """The layers of the national (admitted OSM India) styles, 'streets' or 'dark': the approved look, drawn from the
    named values above."""
    colour = PALETTE[theme]
    suffix = '-dark' if theme == 'dark' else ''

    def layer(id, kind, source, paint, **more):
        return {'id': id, 'type': kind, 'source': 'basemap', 'source-layer': source, 'paint': paint, **more}

    def classes(names):
        return ['in', CLASS, ['literal', names]]

    out = [{'id': 'background', 'type': 'background', 'paint': {'background-color': colour['land']}},
           layer('land', 'fill', 'land', {'fill-color': ['match', CLASS, *[v for name, found in LAND_CLASSES.items()
                                                                          for v in (found, colour[name])], colour['land']]}),
           layer('land-shine', 'line', 'land', {'line-color': colour['park-shine'], 'line-width': 1.2, 'line-blur': .6},
                 minzoom=13, filter=classes(LAND_CLASSES['park'])),
           layer('water', 'fill', 'water', {'fill-color': colour['water']}),
           # A polygon's inside is on the right of its line, so a positive offset stays in the water.
           layer('water-depth', 'line', 'water', {'line-color': colour['water-depth'], 'line-width': ramp(EDGE),
                                                  'line-blur': ramp(EDGE), 'line-offset': ramp(half(EDGE))}, minzoom=9),
           layer('water-shine', 'line', 'water', {'line-color': colour['water-shine'], 'line-width': 1.1, 'line-blur': .4}, minzoom=12),
           layer('buildings-shadow', 'fill', 'buildings',
                 {'fill-color': colour['shadow'], 'fill-antialias': False,
                  'fill-translate': ['interpolate', ['linear'], ['zoom'],
                                     *[v for zoom, px in SHADOW['offset'].items() for v in (zoom, ['literal', [round(px * .6, 2), px]])]]},
                 minzoom=BUILDINGS_FROM),
           layer('buildings', 'fill', 'buildings', {'fill-color': colour['building'], 'fill-outline-color': colour['building-line']},
                 minzoom=BUILDINGS_FROM)]
    for id, minzoom, levels, width in [('country', 4, ['2'], 1.4), ('state', 5, ['3', '4'], 1), ('district', 8, ['5', '6'], .8),
                                       ('local', 11, ['7', '8', '9', '10'], .7)]:
        out.append(layer('boundaries-' + id, 'line', 'boundaries',
                         {'line-color': colour['boundary'], 'line-width': width, 'line-dasharray': [4, 2]}, minzoom=minzoom,
                         filter=['all', ['==', CLASS, 'administrative'], ['in', ['get', 'admin_level'], ['literal', levels]]]))
    joined = {'line-cap': 'round', 'line-join': 'round'}
    major, primary = ROADS[:2]

    def of_both(change):
        """One zoom curve for the two amber roads, each from its own ramp."""
        zooms = [z for z in major['width'] if z in primary['width'] and z >= SHADOW['from']]
        return ['interpolate', ['exponential', WIDTH_BASE], ['zoom'],
                *[v for z in zooms for v in (z, ['match', CLASS, major['classes'], change(major['width'][z]), change(primary['width'][z])])]]

    amber = classes(major['classes'] + primary['classes'])
    out.append(layer('roads-shadow', 'line', 'roads',
                     {'line-color': colour['shadow'], 'line-width': of_both(lambda w: round(w + 4 * SHADOW['road'], 2)),
                      'line-blur': 2 * SHADOW['road'], 'line-translate': [.6, 1.4]},
                     minzoom=SHADOW['from'], filter=amber, layout=joined))
    for road in reversed(ROADS):
        out.append(layer(f"roads-{road['id']}-casing", 'line', 'roads',
                         {'line-color': colour[road['colour'] + '-casing'],
                          'line-width': ramp(road['width'], WIDTH_BASE, 2 * road['casing'])},
                         minzoom=max(road['minzoom'], road['casing_from']), filter=classes(road['classes']), layout=joined))
    for road in reversed(ROADS):
        out.append(layer(f"roads-{road['id']}", 'line', 'roads',
                         {'line-color': colour[road['colour']], 'line-width': ramp(road['width'], WIDTH_BASE)},
                         minzoom=road['minzoom'], filter=classes(road['classes']), layout=joined))
    out.append(layer('roads-shine', 'line', 'roads',
                     {'line-color': ['match', CLASS, major['classes'], colour['road-major-shine'], colour['road-primary-shine']],
                      'line-width': of_both(lambda w: round(w * SHINE['width'], 2)), 'line-blur': of_both(lambda w: round(w * .2, 2))},
                     minzoom=SHINE['from'], filter=amber, layout=joined))
    # MapLibre places the labels of the last layer first, so the strongest label is drawn last.
    for label in reversed(LABELS):
        layout = {'text-font': STACK, 'text-field': NAME if label.get('maxzoom', 99) <= LOCAL_FROM else TWO_LINES,
                  'text-size': ramp(label['size']), 'text-padding': ramp(label['padding'])}
        if label['source'] == 'roads':
            # The second line runs inside a bend, where its letters would meet: such a road is named on a straighter stretch.
            layout.update({'symbol-placement': 'line', 'symbol-spacing': 400,
                           'text-max-angle': ['step', ['zoom'], 45, LOCAL_FROM, ROAD_BEND]})
        elif label['source'] == 'pois':
            layout.update({'icon-image': ['match', CLASS, *[v for name, found in icons.CLASSES.items() for v in (found, name + suffix)],
                                          ['case', ['==', ['slice', CLASS, 0, 5], 'shop:'], icons.SHOP + suffix, 'poi' + suffix]],
                           'icon-size': 1, 'icon-padding': ramp(label['padding']), 'text-max-width': 8,
                           'text-variable-anchor': ['top', 'bottom', 'left', 'right'], 'text-radial-offset': 1.2,
                           'text-justify': 'auto', 'text-optional': False})
        else:
            layout.update({'text-max-width': 8})
        if 'spaced' in label:
            layout.update({'text-transform': 'uppercase', 'text-letter-spacing': label['spaced']})
        more = {'filter': classes(label['classes'])} if label['classes'] else {'filter': ['any', ['has', 'name'], ['has', 'name:en']]}
        if 'maxzoom' in label:
            more['maxzoom'] = label['maxzoom']
        out.append(layer(label['id'], 'symbol', label['source'],
                         {'text-color': colour[label['colour']], 'text-halo-color': colour['halo'], 'text-halo-width': HALO_WIDTH},
                         minzoom=label['minzoom'], layout=layout, **more))
    return out


def synthetic_layers(theme):
    """The nine plain layers of the synthetic fixture's styles; browser specs read its multi-script labels.

    The place icon is drawn 24 px wide: at its full 28 px the library's icon hides the cafe, whose id the specs read."""
    dark=theme=='dark'
    bg,land,water,building,road,border,text,halo=('#14232e','#203b39','#184d68','#48586c','#edbe69','#a6b0c3','#f4f7fc','#14232e') if dark else ('#f5f2e9','#dbe8cc','#a8d5e8','#d4c7b7','#b16b29','#687688','#1d3446','#ffffff')
    def layer(id,kind,source,paint,**kw):return {'id':id,'type':kind,'source':'basemap','source-layer':source,'paint':paint,**kw}
    font={'text-font':STACK,'text-size':16,'text-max-width':16}
    return [{'id':'background','type':'background','paint':{'background-color':bg}},
        layer('land','fill','land',{'fill-color':land}),layer('water','fill','water',{'fill-color':water}),
        layer('buildings','fill','buildings',{'fill-color':building,'fill-outline-color':border},minzoom=13),
        layer('boundaries','line','boundaries',{'line-color':border,'line-width':1.5,'line-dasharray':[4,2]}),
        layer('roads','line','roads',{'line-color':road,'line-width':['interpolate',['linear'],['zoom'],4,1,14,4,22,12]}),
        layer('road-labels','symbol','roads',{'text-color':text,'text-halo-color':halo,'text-halo-width':2},minzoom=12,layout={**font,'symbol-placement':'line','text-field':['coalesce',['get','name:en'],['get','name'],'']}),
        layer('place-labels','symbol','labels',{'text-color':text,'text-halo-color':halo,'text-halo-width':2},layout={**font,'text-anchor':'bottom','text-offset':[0,-2],'text-variable-anchor':['bottom','top','left','right'],'text-field':['format',['coalesce',['get','name'],''],{},['case',['has','name:hi'],['concat','\n',['get','name:hi']],''],{},['case',['has','name:kn'],['concat','\n',['get','name:kn']],''],{}]}),
        layer('pois','symbol','pois',{'text-color':text,'text-halo-color':halo,'text-halo-width':2},minzoom=12,layout={**font,'icon-image':'poi','icon-size':24/28,'text-field':['coalesce',['get','name'],'Unnamed POI'],'text-offset':[0,1.5],'text-anchor':'top','text-size':13})]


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
    # Every range any pinned font covers (scripts/mapassets/glyphs.py, hash-locked in glyph-lock.json).
    for label,data in glyphs.load().items():
        write(f'glyphs/{label}.pbf',data,'application/x-protobuf')
    for scale in [1,2]:
        suffix='' if scale==1 else '@2x'
        png,index=sprite(scale)
        write('sprites/poi'+suffix+'.png',png,'image/png')
        js('sprites/poi'+suffix+'.json',index)
    schema=SCHEMAS[real].read_bytes(); write('schema.json',schema,'application/json')
    attribution = OSM_ATTRIBUTION if real else 'MapsService self-authored synthetic fixture; no actual India coverage'
    js('capabilities.json',{'streets':True,'dark':True,'terrain':False,'hillshade':False,'satellite':False,'hybrid':False,'reason':'No admitted DEM or imagery release','scripts':SCRIPT_NAMES,'scope':('OpenStreetMap India basemap only; postal, coverage, political and elevation data are not part of it. Other scripts and language-wide shaping acceptance remain open.' if real else 'Reviewed tiny fixtures only; other scripts and language-wide shaping acceptance remain open.')})
    write('ATTRIBUTION.txt',((OSM_ATTRIBUTION_TEXT+'\nMap data: OpenStreetMap, available under the Open Database Licence 1.0 (https://opendatacommons.org/licenses/odbl/1-0/).' if real else attribution)+'\nFonts: unmodified Noto fonts, SIL Open Font License 1.1; see fonts/OFL.txt and font-lock.json.\nSprites and styles: original MapsService artwork.\n').encode(),'text/plain; charset=utf-8')
    for theme in PALETTE:
        js('styles/'+theme+'.json',{'version':8,'name':'MapsService '+theme,'metadata':{'schema_id':json.loads(schema)['id'],'synthetic':not real,'supported_scripts':['Latin',*glyphs.SCRIPTS]},'glyphs':'{{ASSETS}}/glyphs/{fontstack}/{range}.pbf','font-faces':{
            f'Noto Sans {script} Regular':[{'url':'{{ASSETS}}/fonts/NotoSans'+script+'-Regular.ttf','unicode-range':[block]}] for script,block in glyphs.SCRIPTS.items()},
            'sprite':'{{ASSETS}}/sprites/poi','sources':{'basemap':{'type':'vector','url':'{{TILEJSON}}','promoteId':'feature_ref','attribution':attribution}},'layers':national_layers(theme) if real else synthetic_layers(theme)})
    manifest={'version':1,'synthetic':not real,'production_admitted':real,**({'source_sha256':source_sha256} if real else {}),'schema_sha256':files['schema.json']['sha256'],'files':files}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
    return manifest

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('output',type=Path);ap.add_argument('--osm-india-source-sha256',help='build the admitted OSM India display bundle for this source hash');a=ap.parse_args();build(a.output.resolve(),a.osm_india_source_sha256);print(sha(a.output/'manifest.json'))
