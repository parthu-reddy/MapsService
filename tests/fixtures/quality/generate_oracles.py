"""Rebuild independent WGS84 polygon fixtures with the existing pinned oracle.
Run: .tools/topology-oracle/bin/python tests/fixtures/quality/generate_oracles.py
This is a test-data authoring tool, never the application metric implementation.
"""
from pathlib import Path
import hashlib,json
import geographiclib
from geographiclib.geodesic import Geodesic
ROOT=Path(__file__).parent
features=[];oracles=[]
for lat in [10,30]:
    coords=[[77.123456789012,lat],[77.133456789012,lat],[77.133456789012,lat+.01],[77.123456789012,lat+.01],[77.123456789012,lat]]
    polygon=Geodesic.WGS84.Polygon()
    for lon,y in coords[:-1]:polygon.AddPoint(y,lon)
    n,perimeter,area=polygon.Compute(False,True)
    features.append(dict(type='Feature',properties=dict(source_feature_id='metric-'+str(lat),postal_code='123456',state_id='synthetic-state',review_stratum='rural'),geometry=dict(type='Polygon',coordinates=[coords])))
    oracles.append(dict(source_feature_id='metric-'+str(lat),area_m2=abs(area),perimeter_m=perimeter))
(ROOT/'metrics.json').write_text(json.dumps(dict(type='FeatureCollection',features=features),indent=2)+'\n')
(ROOT/'metric-oracles.json').write_text(json.dumps(dict(oracle='GeographicLib '+geographiclib.__version__+' Python WGS84 polygon accumulator; independently invoked from Go/PostGIS',oracle_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),area_absolute_tolerance_m2=.002,length_absolute_tolerance_m=.000002,records=oracles),indent=2)+'\n')
