#!/usr/bin/env python3
"""Independent authored reachability/order checks over retained native API output."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,sys
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ring_contains(p,ring):
 x,y=p;inside=False
 for a,b in zip(ring,ring[1:]):
  if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:inside=not inside
 return inside
def contains(p,geometry):
 polygons=[geometry['coordinates']] if geometry['type']=='Polygon' else geometry['coordinates']
 return any(ring_contains(p,rings[0]) and not any(ring_contains(p,h) for h in rings[1:]) for rings in polygons)
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('native_report',type=Path);a=ap.parse_args();native=a.native_report.resolve();data=json.loads(native.read_text())
 out=ROOT/'evidence/P12/analysis-oracles'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True);errors=[];checks=[]
 if data.get('status')!='passed':errors.append('Native report did not pass')
 capture=native.parent/'results/http.jsonl';rows=[json.loads(x) for x in capture.read_text().splitlines()];measurements=[]
 for row in rows:
  if row['status']!=200:continue
  q=row['request'];d=row['response'].get('data',{})
  if row['path'].endswith('/isochrones') and q['metric']=='time_s':
   # Authored A-B is a forward 30 km/h edge. A+0.001 is ~108 m
   # away; D requires the long one-way detour. These points are well
   # separated from the cutoff and do not assume a precise raster boundary.
   f=d['contours'][0];checks.append(dict(case='authored_30_second_reachability',near_forward_point_inside=contains((77.651,12.95),f['geometry']),detour_node_outside=not contains((77.65,12.955),f['geometry']),remote_component_outside=not contains((77.814,12.953),f['geometry'])))
  if row['path'].endswith('/optimise') and len(q['stops'])==4 and q['endpoint_policy']=='fixed_start_fixed_end':checks.append(dict(case='authored_oneway_open_stop_order',order=d['order'],expected=[0,2,1,3],passed=d['order']==[0,2,1,3]))
  if row['path'].endswith('/matrix') and len(q['sources'])==25:
   unique=len({(x['lon'],x['lat']) for x in q['sources']});measurements.append(dict(sources=25,targets=25,distinct_source_points=unique,duration_ms=row['duration_ms'],within_20_second_engineering_budget=row['duration_ms']<20000,meets_3_second_pilot_target=row['duration_ms']<=3000))
 if len(checks)!=2 or not measurements:errors.append('Incomplete authored oracle inventory')
 for c in checks:
  if c.get('case')=='authored_30_second_reachability' and not all(c[k] for k in ['near_forward_point_inside','detour_node_outside','remote_component_outside']):errors.append('Native contour differs from authored reachable/unreachable points')
  if c.get('case')=='authored_oneway_open_stop_order' and not c['passed']:errors.append('Native stop order differs from independently authored minimum')
 report=dict(status='failed' if errors else 'passed',errors=errors,checks=checks,measurements=measurements,inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),native,capture,ROOT/'scripts/routingprofiles/fixtures.py']},scope='Independent well-separated authored reachability points and directed occurrence-order oracle over actual native output. No pointwise polygon guarantee, India coverage or pilot latency acceptance.',production_ready=False)
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=errors),indent=2));return bool(errors)
if __name__=='__main__':sys.exit(main())
