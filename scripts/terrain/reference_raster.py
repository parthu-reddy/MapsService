#!/usr/bin/env python3
"""Freeze independent references from the original TIFF, never converted f32.

Bounded approved tile only. No admission, download, source rewrite or activation.
"""
import argparse,datetime as dt,hashlib,json,math,time
from pathlib import Path
from PIL import Image,__version__

def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--profiles-input',type=Path);a=p.parse_args();assert __version__=='12.3.0';assert not a.output.exists();started=time.monotonic()
 with a.source.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
 assert digest=='a58736cc901e3baca38721d0dd4b1048bf2a67328592e93420c7413d5012ae02'
 image=Image.open(a.source);assert image.size==(3600,3600) and image.mode=='F';west,north=image.tag_v2[33922][3:5];step=image.tag_v2[33550][0];image.load()
 def sample(lon,lat,bilinear):
  x,y=(lon-west)/step,(north-lat)/step
  assert 0<=x<=3599 and 0<=y<=3599
  if not bilinear:return image.getpixel((math.floor(x+.5),math.floor(y+.5)))
  ix,iy=math.floor(x),math.floor(y);fx,fy=x-ix,y-iy
  return sum(image.getpixel((min(3599,ix+dx),min(3599,iy+dy)))*w for dx,dy,w in [(0,0,(1-fx)*(1-fy)),(1,0,fx*(1-fy)),(0,1,(1-fx)*fy),(1,1,fx*fy)])
 if a.profiles_input:
  native=json.loads(a.profiles_input.read_text());assert native['status']=='passed' and native['source_sha256']==digest
  checked=[]
  for profile in native['profiles']:
   samples=profile['samples'];assert profile['dem']['synthetic'] is False and profile['interpolation']=='none'
   assert samples[0]['chainage_m']==0 and samples[-1]['chainage_m']==profile['length_m']
   maximum=0
   for i,row in enumerate(samples):
    assert row['status']=='sampled_nearest' and row['elevation'] is not None
    if i:assert row['chainage_m']>samples[i-1]['chainage_m']
    lon,lat=row['position'];expected=sample(lon,lat,False)/(0.3048 if profile['elevation_unit']=='ft' else 1)
    maximum=max(maximum,abs(expected-row['elevation']));assert abs(expected-row['elevation'])<1e-8
    # Independently verify each location lies at its recorded spherical
    # chainage along the known two-endpoint polyline, including traversal.
    def arc(a,b):
     a,b=[math.radians(v) for v in a],[math.radians(v) for v in b]
     dot=math.sin(a[1])*math.sin(b[1])+math.cos(a[1])*math.cos(b[1])*math.cos(a[0]-b[0])
     return 6371008.8*math.acos(min(1,max(-1,dot)))
    assert abs(arc(samples[0]['position'],row['position'])-row['chainage_m'])<0.02
   checked.append({'unit':profile['elevation_unit'],'profile_id':profile['id'],'samples':len(samples),'max_source_reference_error':maximum,'endpoint_included':True,'datum':profile['dem']['vertical_datum'],'dem_release':profile['dem']['dem_release']})
  a.output.write_text(json.dumps({'status':'passed','source_sha256':digest,'profiles_checked':checked,'scope':'All actual-profile samples checked against original TIFF nearest cells, independent spherical chainage/order/endpoints and m/ft. This is source/reference agreement, not independent surveyed accuracy.','elapsed_seconds':time.monotonic()-started},indent=2)+'\n');print(json.dumps({'status':'passed','profiles':len(checked),'samples':sum(x['samples'] for x in checked)}));return
 tiles=[]
 for x in [11723,11724]:
  heights=[]
  for row in range(256):
   lat=math.degrees(math.atan(math.sinh(math.pi*(1-2*(7596*256+row+.5)/(256*16384)))))
   for col in range(256):heights.append(sample((x*256+col+.5)/(256*16384)*360-180,lat,True))
  tiles.append({'xyz':[14,x,7596],'heights_m':heights})
 # Nonuniform three-vertex polyline with pre-frozen nearest original-cell
 # values. Original TIFF references are independent from profile/f32 code.
 positions=[[77.590,12.974],[77.596,12.977],[77.604,12.974]]
 cells=[{'position':[west+c*step,north-r*step],'elevation_m':image.getpixel((c,r))} for c,r in [(2124,94),(2145,83),(2174,94),(2125,95),(2146,84)]]
 a.output.parent.mkdir(parents=True,exist_ok=True);result={'status':'reference_values_frozen','source_sha256':digest,'source_path':str(a.source),'created_at_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'rows':3600,'columns':3600,'west':west,'north':north,'step':step,'tiles':tiles,'profile_vertices':positions,'nearest_cells':cells,'scope':'Original TIFF cell and bilinear interpolation references only; no independently surveyed accuracy, source admission, historical mask/epoch or road-deck inference.','elapsed_seconds':time.monotonic()-started};a.output.write_text(json.dumps(result,separators=(',',':'))+'\n');print(json.dumps({'status':result['status'],'pixels':131072,'bytes':a.output.stat().st_size,'elapsed_seconds':result['elapsed_seconds']}))
if __name__=='__main__':main()
