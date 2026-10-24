#!/usr/bin/env python3
"""Independent frozen topology/GeographicLib oracle; no application algorithm."""
from pathlib import Path
import json,sys
from geographiclib.geodesic import Geodesic
ROOT=Path(__file__).resolve().parents[2]
def main():
 data=json.loads((ROOT/'experiments/P02/topology/fixtures.json').read_text())
 borders={
  'edge':[[[77.001,12],[77.001,12.001]]],
  'edge_reversed_ring':[[[77.001,12],[77.001,12.001]]],
  'partial_edge':[[[77.001,12.0002],[77.001,12.0008]]],
  'tiny_positive_edge':[[[77.001,12.000999999],[77.001,12.001]]],
  'hole_edge':[[[77.002,12.003],[77.002,12.005]]],
  'multipart_remote_contact':[[[77.001,12],[77.001,12.001]]],
 }
 data['cases'] += [
  dict(id='hole_fill',a='POLYGON((77 12,77.01 12,77.01 12.01,77 12.01,77 12),(77.002 12.002,77.002 12.008,77.008 12.008,77.008 12.002,77.002 12.002))',b='POLYGON((77.002 12.002,77.008 12.002,77.008 12.008,77.002 12.008,77.002 12.002))',expected='EDGE_NEIGHBOUR'),
  dict(id='multipart_double',a='MULTIPOLYGON(((77 12,77.001 12,77.001 12.001,77 12.001,77 12)),((77 12.002,77.001 12.002,77.001 12.003,77 12.003,77 12.002)))',b='POLYGON((77.001 12,77.002 12,77.002 12.003,77.001 12.003,77.001 12))',expected='EDGE_NEIGHBOUR'),
  dict(id='zigzag',a='POLYGON((77 12,77.001 12,77.0012 12.0003,77.0008 12.0007,77.001 12.001,77 12.001,77 12))',b='POLYGON((77.001 12,77.002 12,77.002 12.001,77.001 12.001,77.0008 12.0007,77.0012 12.0003,77.001 12))',expected='EDGE_NEIGHBOUR')]
 borders.update(hole_fill=[[[77.002,12.002],[77.008,12.002],[77.008,12.008],[77.002,12.008],[77.002,12.002]]],multipart_double=[[[77.001,12],[77.001,12.001]],[[77.001,12.002],[77.001,12.003]]],zigzag=[[[77.001,12],[77.0012,12.0003],[77.0008,12.0007],[77.001,12.001]]])
 for c in data['cases']:
  c['a']=c.get('a',data['base'])
  if c['id'] in borders:
   c['oracle_shared_border_m']=sum(Geodesic.WGS84.Inverse(a[1],a[0],b[1],b[0])['s12'] for line in borders[c['id']] for a,b in zip(line,line[1:]))
   c['oracle_border_lines']=borders[c['id']]
 # Meridian-facing polygon edges give independent minimum gaps at both
 # latitudes. Below/equal/above are relative to the pinned reported metre
 # precision; exact positive gaps remain diagnostics or disjoint in every case.
 for lat in [10,30]:
  for metres in [2.999,3,3.001]:
   p=Geodesic.WGS84.Direct(lat,77,0,metres);y=p['lat2']
   data['cases'].append(dict(id=f'gap_{lat}_{metres}',a=f'POLYGON((77 {lat-.001},77.001 {lat-.001},77.001 {lat},77 {lat},77 {lat-.001}))',b=f'POLYGON((77 {y:.17g},77.001 {y:.17g},77.001 {y+.001:.17g},77 {y+.001:.17g},77 {y:.17g}))',expected='PROXIMITY_DIAGNOSTIC' if metres<=3 else 'DISJOINT',oracle_distance_m=Geodesic.WGS84.Inverse(lat,77,y,77)['s12']))
 data['metric_tolerance_m']=.000002
 data['diagnostic_policy']='distance_m reported to 1e-8 m, inclusive <=3; exact gap is never adjacency'
 data['oracle']='Independent GeographicLib WGS84 plus manually declared common-border vertices'
 Path(sys.argv[1]).write_text(json.dumps(data,indent=2)+'\n')
if __name__=='__main__':main()
