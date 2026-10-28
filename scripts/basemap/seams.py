"""Independent existing authored seam/corner oracle; no source reparse/build."""
import math

def verify(decoded):
    tiles=decoded['tiles'];corners={}
    def feature(x,y,layer,ref):
        tile=next(t for t in tiles if (t['z'],t['x'],t['y'])==(14,x,y))
        matches=[f for f in tile['layers'][layer] if f['properties']['feature_ref']==ref]
        if len(matches)!=1:raise ValueError('duplicate/missing seam source identity')
        return matches[0]['geometry']
    for x in [11723,11724]:
        for y in [7595,7596]:
            land=feature(x,y,'land','osm:way:301');label=feature(x,y,'labels','osm:node:3')
            xs=[p[0] for ring in land for p in ring];ys=[p[1] for ring in land for p in ring]
            # The authored polygon spans the vertical/horizontal corner. Clipping
            # must include the same declared128-unit buffer on every interior side.
            if (max(xs)!=4224 if x==11723 else min(xs)!=-128):raise ValueError('polygon x seam buffer')
            if (max(ys)!=4224 if y==7595 else min(ys)!=-128):raise ValueError('polygon y seam buffer')
            expected=[(11724-x)*4096,(7596-y)*4096]
            if label!=[[expected]]:raise ValueError('corner label coordinate')
            corners[f'{x}/{y}']={'polygon':land,'label':label}
    left,right=[feature(x,7596,'roads','osm:way:1') for x in [11723,11724]]
    if max(p[0] for part in left for p in part)!=4224 or min(p[0] for part in right for p in part)!=-128:raise ValueError('road128-unit buffer')
    if {p[1] for part in left for p in part}!={p[1] for part in right for p in part}:raise ValueError('road seam y mismatch')
    return {'corners':corners,'road_left':left,'road_right':right,'source_ids':['osm:way:1','osm:way:301','osm:node:3'],'buffer_mvt_units':128,'extent':4096}
