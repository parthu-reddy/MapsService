"""Shared independently authored basemap identity and geometry assertions."""
import math

def verify(tiles, oracle):
    def refs(zoom,layer):return {f['properties']['feature_ref'] for t in tiles if t['z']==zoom for f in t['layers'].get(layer,[])}
    for layer,expected in oracle['z14_references'].items():
        if refs(14,layer)!=set(expected):raise ValueError('independent layer oracle '+layer+': '+str(refs(14,layer)))
    for row in oracle['zoom_transitions']:
        if row['ref'] in refs(row['absent'],row['layer']) or row['ref'] not in refs(row['present'],row['layer']):raise ValueError('independent zoom oracle '+str(row))
    properties=[f['properties'] for t in tiles if t['z']==14 for fs in t['layers'].values() for f in fs]
    city=next(p for p in properties if p['feature_ref']=='osm:node:1')
    if city['name:hi']!='परीक्षण' or city['name:kn']!='ಪರೀಕ್ಷೆ':raise ValueError('Unicode changed')
    bench=next(p for p in properties if p['feature_ref']=='osm:node:4')
    if 'name' in bench:raise ValueError('invented unknown name')
    large=next(p for p in properties if p['feature_ref']=='osm:way:9007199254740993')
    if large['osm_id']!='9007199254740993':raise ValueError('large ID precision loss')
    road=next(p for p in properties if p['feature_ref']=='osm:way:1')
    if any(road[k]!=v for k,v in dict(bridge='yes',layer='1',oneway='yes',access='private').items()):raise ValueError('grade/access changed')

    def feature(address,layer,ref):
        tile=next(t for t in tiles if [t['z'],t['x'],t['y']]==address)
        return next(f for f in tile['layers'][layer] if f['properties']['feature_ref']==ref)
    point=oracle['point'];geom=feature(point['tile'],'labels',point['ref'])['geometry'];px,py=geom[0][0];z,x,y=point['tile']
    expected_x=(point['lon']+180)/360*2**z*4096-x*4096
    expected_y=(1-math.asinh(math.tan(math.radians(point['lat'])))/math.pi)/2*2**z*4096-y*4096
    if abs(px-expected_x)>1 or abs(py-expected_y)>1:raise ValueError('independent Mercator quantisation oracle')
    hole=oracle['polygon_hole'];rings=feature(hole['tile'],'water',hole['ref'])['geometry']
    if len(rings)!=hole['rings']:raise ValueError('polygon hole lost')
    area=lambda ring:sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(ring,ring[1:]))
    if area(rings[0])*area(rings[1])>=0:raise ValueError('polygon hole winding')
    seam=oracle['seam'];left=feature(seam['tiles'][0],'roads',seam['ref'])['geometry'];right=feature(seam['tiles'][1],'roads',seam['ref'])['geometry']
    if max(p[0] for part in left for p in part)<=4096 or min(p[0] for part in right for p in part)>=0:raise ValueError('missing seam buffer')
    left_y={p[1] for part in left for p in part};right_y={p[1] for part in right for p in part}
    if left_y!=right_y:raise ValueError('horizontal seam geometry does not agree')
    corner=refs(14,'labels')
    if 'osm:node:3' not in corner:raise ValueError('corner label lost')
    return dict(point_expected=[expected_x,expected_y],point_observed=[px,py],water_rings=rings,seam_left=left,seam_right=right)

