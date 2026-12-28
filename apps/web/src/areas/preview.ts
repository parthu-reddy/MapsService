import {EARTH_RADIUS_M} from '../earth';
import type {Polygon,MultiPolygon} from 'geojson';

// Mean-radius spherical estimate for responsive draft feedback only. Canonical
// saved measurements come from the server WGS84 geography calculation.
const DEGREES=Math.PI/180,POSITIONS=25000;
export function approximateAreaM2(geometry:Polygon|MultiPolygon):number|null {
 const parts=geometry.type==='Polygon'?[geometry.coordinates]:geometry.type==='MultiPolygon'?geometry.coordinates:null;
 if(!parts?.length)return null;
 let total=0,positions=0;
 for(const rings of parts){
  if(!rings.length)return null;
  let part=0;
  for(const [index,ring] of rings.entries()){
   positions+=ring.length;if(positions>POSITIONS||ring.length<4)return null;
   const first=ring[0],last=ring.at(-1)!;
   if(first.length!==2||last[0]!==first[0]||last[1]!==first[1])return null;
   let integral=0;
   for(let i=0;i<ring.length-1;i++){
    const a=ring[i],b=ring[i+1];
    if(a.length!==2||b.length!==2||![...a,...b].every(Number.isFinite)||Math.abs(a[0])>180||Math.abs(b[0])>180||Math.abs(a[1])>90||Math.abs(b[1])>90||Math.abs(b[0]-a[0])>180)return null;
    integral+=(b[0]-a[0])*DEGREES*(Math.sin(a[1]*DEGREES)+Math.sin(b[1]*DEGREES));
   }
   part+=(index?-1:1)*Math.abs(integral)*EARTH_RADIUS_M*EARTH_RADIUS_M/2;
  }
  if(!Number.isFinite(part)||part<=0)return null;
  total+=part;
 }
 return Number.isFinite(total)&&total>0?total:null;
}
