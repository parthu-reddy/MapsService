import type {Polygon, Position} from 'geojson';

export type VertexOperation={type:'move';position:Position}|{type:'insert-midpoint'}|{type:'remove'};

const validPoint=(p:unknown):p is Position=>Array.isArray(p)&&p.length===2&&
  p.every(v=>typeof v==='number'&&Number.isFinite(v))&&Math.abs(p[0])<=180&&Math.abs(p[1])<=90;

// Operate on one simple editor ring. Canonical holes and part bindings stay
// with the composition adapter; full topology validation remains server work.
export function editRingVertex(geometry:Polygon,index:number,operation:VertexOperation):Polygon{
  const ring=geometry.coordinates[0];
  if(geometry.type!=='Polygon'||geometry.coordinates.length!==1||!Array.isArray(ring)||ring.length<4||
      !ring.every(validPoint)||ring[0][0]!==ring.at(-1)![0]||ring[0][1]!==ring.at(-1)![1]){
    throw new Error('Expected one valid closed 2D ring');
  }
  const vertices=structuredClone(ring.slice(0,-1));
  if(!Number.isInteger(index)||index<0||index>=vertices.length)throw new Error('Choose an existing vertex');
  if(operation.type==='move'){
    if(!validPoint(operation.position))throw new Error('Coordinate must be finite longitude/latitude in range');
    vertices[index]=[...operation.position];
  }else if(operation.type==='insert-midpoint'){
    const a=vertices[index],b=vertices[(index+1)%vertices.length];
    if(Math.abs(a[0]-b[0])>180)throw new Error('Split the antimeridian edge before inserting a midpoint');
    // Match this preview's adapter coordinatePrecision: 9. Raw floating-point
    // addition can otherwise create a 77.61500000000001 longitude that the
    // actual candidate correctly rejects as excessive precision.
    const midpoint=[Number(((a[0]+b[0])/2).toFixed(9)),Number(((a[1]+b[1])/2).toFixed(9))];
    if([a,b].some(p=>p[0]===midpoint[0]&&p[1]===midpoint[1]))throw new Error('Edge is too short to split at the editor precision');
    vertices.splice(index+1,0,midpoint);
  }else if(operation.type==='remove'){
    if(vertices.length<=3)throw new Error('A ring needs at least three vertices');
    vertices.splice(index,1);
  }else throw new Error('Unsupported vertex operation');
  if(new Set(vertices.map(p=>JSON.stringify(p))).size<3)throw new Error('A ring needs three distinct vertices');
  return {type:'Polygon',coordinates:[[...vertices,[...vertices[0]]]]};
}
