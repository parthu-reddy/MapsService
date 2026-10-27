#!/usr/bin/env python3
"""Independent GeographicLib WGS84 query-area fixtures, not the SQL guard."""
import json,sys
from geographiclib.geodesic import Geodesic

def area(bounds):
 west,south,east,north=bounds;p=Geodesic.WGS84.Polygon()
 for lat,lon in [(south,west),(south,east),(north,east),(north,west)]:p.AddPoint(lat,lon)
 return abs(p.Compute()[2])

rows=[]
for delta in [-1,0,1]:
 target=2_500_000_000+delta;low,high=.001,.5
 for _ in range(80):
  mid=(low+high)/2;bounds=[77.35,12.98-mid,77.85,12.98+mid]
  if area(bounds)<=target:low=mid
  else:high=mid
 bounds=[77.35,12.98-low,77.85,12.98+low]
 rows.append({'bbox':bounds,'nominal_area_m2':target,'independent_area_m2':area(bounds),'expected_status':200 if delta<=0 else 422})
json.dump({'oracle':'GeographicLib WGS84 geodesic polygon area','area_limit_m2':2_500_000_000,'cases':rows},sys.stdout,indent=2);print()
