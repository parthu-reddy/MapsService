// Conservative planar preview guard for small ordinary geographic fixtures.
// Reject unresolved dateline/polar cases. Actual server/PostGIS topology and
// geodesic policy remain required; this never repairs or snaps coordinates.
import type {Feature, Polygon, MultiPolygon, Position} from 'geojson';
function equal(a:Position,b:Position):boolean{return a[0]===b[0] && a[1]===b[1];}
function cross(a:Position,b:Position,c:Position):number{return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);}
function on(a:Position,b:Position,p:Position):boolean{return cross(a,b,p)===0 && p[0]>=Math.min(a[0],b[0]) && p[0]<=Math.max(a[0],b[0]) && p[1]>=Math.min(a[1],b[1]) && p[1]<=Math.max(a[1],b[1]);}
function intersects(a:Position,b:Position,c:Position,d:Position):boolean {
  const x=cross(a,b,c),y=cross(a,b,d),u=cross(c,d,a),v=cross(c,d,b);
  return (Math.sign(x)!==Math.sign(y) && Math.sign(u)!==Math.sign(v) && x!==0 && y!==0 && u!==0 && v!==0) || on(a,b,c) || on(a,b,d) || on(c,d,a) || on(c,d,b);
}
// -1 outside, 0 boundary, 1 inside; exact input coordinates, no tolerance.
export function pointInRing(p:Position,ring:Position[]):number {
  let inside=false;
  for(let i=0;i<ring.length-1;i++){
    const a=ring[i],b=ring[i+1];if(on(a,b,p))return 0;
    if((a[1]>p[1])!==(b[1]>p[1]) && p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0])inside=!inside;
  }return inside?1:-1;
}
function ringIntersects(a:Position[],b:Position[]):boolean {
  for(let i=0;i<a.length-1;i++)for(let j=0;j<b.length-1;j++)if(intersects(a[i],a[i+1],b[j],b[j+1]))return true;
  return false;
}
function validRing(ring:Position[]):void {
  if(ring.length>500)throw new Error('Preview ring vertex limit exceeded');
  const seen=new Set<string>();
  for(let i=0;i<ring.length-1;i++){
    const a=ring[i],b=ring[i+1];
    if(Math.abs(a[1])>=85 || Math.abs(b[0]-a[0])>180)throw new Error('Unsupported preview dateline or polar geometry');
    const key=JSON.stringify(a);if(seen.has(key) || equal(a,b))throw new Error('Repeated or collapsed ring vertex');seen.add(key);
    for(let j=i+1;j<ring.length-1;j++){
      if(j===i+1 || (i===0 && j===ring.length-2))continue;
      if(intersects(a,b,ring[j],ring[j+1]))throw new Error('Self-intersecting ring');
    }
    // Adjacent collinear reversal overlaps itself; straight extra vertices are legal.
    const c=ring[(i+2)%(ring.length-1)];
    if(cross(a,b,c)===0 && (on(a,b,c) || on(b,c,a)))throw new Error('Overlapping adjacent ring edges');
  }
  if(seen.size<3)throw new Error('Ring needs three distinct vertices');
  // Origin-shifted shoelace avoids cancellation from large absolute longitude.
  const origin=ring[0];let area=0;
  for(let i=1;i<ring.length-2;i++)area+=cross(origin,ring[i],ring[i+1]);
  if(area===0)throw new Error('Zero-area ring');
}
export function validatePreviewTopology(feature:Feature<Polygon|MultiPolygon>):void {
  const parts=feature.geometry.type==='Polygon'?[feature.geometry.coordinates]:feature.geometry.coordinates;
  if(parts.length>16 || parts.reduce((n,p)=>n+p.length,0)>64)throw new Error('Preview component limit exceeded');
  if(parts.reduce((n,p)=>n+p.reduce((m,r)=>m+r.length,0),0)>2000)throw new Error('Preview total vertex limit exceeded');
  for(const part of parts){
    for(const ring of part)validRing(ring);
    for(let h=1;h<part.length;h++){
      if(pointInRing(part[h][0],part[0])!==1 || ringIntersects(part[h],part[0]))throw new Error('Hole must be strictly inside its own exterior');
      for(let k=1;k<h;k++)if(ringIntersects(part[h],part[k]) || pointInRing(part[h][0],part[k])>=0 || pointInRing(part[k][0],part[h])>=0)throw new Error('Overlapping or nested holes');
    }
  }
  const filled=(p:Position,part:Position[][])=>pointInRing(p,part[0])===1 && part.slice(1).every(h=>pointInRing(p,h)===-1);
  for(let i=0;i<parts.length;i++)for(let j=0;j<i;j++){
    if(parts[i].some(a=>parts[j].some(b=>ringIntersects(a,b))) || filled(parts[i][0][0],parts[j]) || filled(parts[j][0][0],parts[i]))throw new Error('Parts must be disconnected in this preview');
  }
}
