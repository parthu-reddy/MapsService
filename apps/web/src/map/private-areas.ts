import type {FeatureCollection,Polygon,MultiPolygon} from 'geojson';
export type PrivateAreaProperties={id:string;revision:number;document_sha256:string;name:string};
export type PrivateAreas=FeatureCollection<Polygon|MultiPolygon,PrivateAreaProperties>;
export const emptyAreas=():PrivateAreas=>({type:'FeatureCollection',features:[]});
export function overlayTile(west:number,south:number,east:number,north:number,zoom:number):string{
 if(![west,south,east,north,zoom].every(Number.isFinite)||south>north)throw Error('Map bounds are unavailable.');
 const point=(lon:number,lat:number,z:number)=>{const n=2**z,p=Math.max(-85.0511287798,Math.min(85.0511287798,lat))*Math.PI/180;return [Math.max(0,Math.min(n-1,Math.floor((lon+180)/360*n))),Math.max(0,Math.min(n-1,Math.floor((1-Math.asinh(Math.tan(p))/Math.PI)/2*n)))];};
 if(west < -180||east>180||east<west)return '0/0/0';
 for(let z=Math.min(18,Math.max(0,Math.floor(zoom)));z>=0;z--){const a=point(west,north,z),b=point(east,south,z);if(a[0]===b[0]&&a[1]===b[1])return `${z}/${a[0]}/${a[1]}`;}
 return '0/0/0';
}
export function privateAreas(value:unknown):PrivateAreas{
 const v=value as PrivateAreas,ids=new Set<string>();let count=0;
 if(!v||v.type!=='FeatureCollection'||!Array.isArray(v.features)||v.features.length>49)throw Error('Invalid private area collection.');
 for(const f of v.features){const p=f?.properties,g=f?.geometry;
  if(f.type!=='Feature'||!p||typeof p.id!=='string'||!(/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/).test(p.id)||f.id!==p.id||ids.has(p.id)||!Number.isSafeInteger(p.revision)||p.revision<1||!(/^[a-f0-9]{64}$/).test(p.document_sha256)||typeof p.name!=='string'||!p.name||new TextEncoder().encode(p.name).length>16384||Object.keys(p).sort().join(',')!=='document_sha256,id,name,revision'||!g||!['Polygon','MultiPolygon'].includes(g.type)||!Array.isArray(g.coordinates))throw Error('Invalid private area identity.');
  ids.add(p.id);const parts=g.type==='Polygon'?[g.coordinates]:g.coordinates;
  if(!parts.length)throw Error('Missing private area geometry.');
  for(const rings of parts){if(!Array.isArray(rings)||!rings.length)throw Error('Invalid private area polygon.');for(const ring of rings){if(!Array.isArray(ring)||ring.length<4)throw Error('Invalid private area ring.');for(const point of ring){if(!Array.isArray(point)||point.length!==2||!point.every(Number.isFinite)||Math.abs(point[0])>180||Math.abs(point[1])>90||++count>5000)throw Error('Private area geometry exceeds display limits.');}if(ring[0][0]!==ring.at(-1)![0]||ring[0][1]!==ring.at(-1)![1])throw Error('Unclosed private area ring.');}}
 }
 return v;
}
