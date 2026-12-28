import {EARTH_RADIUS_M} from '../earth';
import {boundedResponse} from '../net/read-bounded';
export type Point=[number,number];
export type Edge={edge_id:string;segment_id:string;road_id:string;forward:boolean;carriageway:string;level:number;geometry:[Point,Point];shape?:Point[];node_ids:[string,string]};
export type Catalog={road_id:string;graph_release:string;profile_release:string;catalog_sha256:string;edges:Edge[]};
export type Span={edge_id:string;from_ppm:number;to_ppm:number};
export type Selection={road_id:string;scope:string;direction:string;method:string;confidence_permille:number;spans:Span[];anchors:[Point,Point]};
export type Binding={schema_version:1;graph_release:string;profile_release:string;catalog_sha256:string;state:'matched'|'review_required';review_reason?:string;selection:Selection;bindings:(Span&{edge:Edge})[]};
export type Snapshot={id?:string;revision?:number;etag?:string;document_json:string;document_sha256:string;binding:Binding};
export const uuid=/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/;
const pin=/^[a-f0-9]{64}$/;
const identifier=/^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$/;
const decimal=(s:unknown):s is string=>typeof s==='string'&&/^[1-9][0-9]{0,19}$/.test(s)&&BigInt(s)<=18446744073709551615n;
const point=(v:any):v is Point=>Array.isArray(v)&&v.length===2&&v.every(Number.isFinite)&&Math.abs(v[0])<=180&&Math.abs(v[1])<=90;
const ppm=(v:unknown):v is number=>Number.isInteger(v)&&Number(v)>=0&&Number(v)<=1000000;
export function edge(v:any):v is Edge{
 if(!decimal(v?.edge_id)||!identifier.test(v.segment_id)||!uuid.test(v.road_id)||typeof v.forward!=='boolean'||!identifier.test(v.carriageway)||!Number.isInteger(v.level)||Math.abs(v.level)>10||!Array.isArray(v.node_ids)||v.node_ids.length!==2||!v.node_ids.every((n:any)=>typeof n==='string'&&identifier.test(n))||!Array.isArray(v.geometry)||v.geometry.length!==2||!v.geometry.every(point))return false;
 const same=(a:Point,b:Point)=>a[0]===b[0]&&a[1]===b[1],closed=same(v.geometry[0],v.geometry[1]);
 if((v.node_ids[0]===v.node_ids[1])!==closed)return false;
 if(v.shape!==undefined&&(!Array.isArray(v.shape)||v.shape.length<2||v.shape.length>256||!v.shape.every(point)||!v.shape.slice(1).every((p:Point,i:number)=>!same(p,v.shape[i])&&Math.abs(p[0]-v.shape[i][0])<=180)||!same(v.shape[0],v.geometry[0])||!same(v.shape.at(-1),v.geometry[1])))return false;
 if(closed&&(v.shape===undefined||v.shape.length<4||new Set(v.shape.map((p:Point)=>JSON.stringify(p))).size<3))return false;
 return true;
}
export function catalog(v:any):Catalog{if(!uuid.test(v?.road_id)||!identifier.test(v.graph_release)||!identifier.test(v.profile_release)||!pin.test(v.catalog_sha256)||!Array.isArray(v.edges)||!v.edges.length||v.edges.length>1024||v.edges.some((e:any)=>!edge(e)||e.road_id!==v.road_id)||new Set(v.edges.map((e:Edge)=>e.edge_id)).size!==v.edges.length||v.edges.reduce((n:number,e:Edge)=>n+(e.shape?.length??2),0)>8192)throw Error('Road catalogue is invalid.');return v;}
export function roadPage(v:any):{items:{id:string;label:string}[];next_after?:string}{if(!Array.isArray(v?.items)||v.items.length>20||v.items.some((r:any)=>!uuid.test(r.id)||typeof r.label!=='string'||new TextEncoder().encode(r.label).length>256)||new Set(v.items.map((r:any)=>r.id)).size!==v.items.length||v.next_after!==undefined&&!uuid.test(v.next_after))throw Error('Road list is invalid.');return v;}
export function fraction(text:string){if(!/^(?:0|[1-9][0-9]?|100)(?:\.[0-9]{1,4})?$/.test(text))throw Error('Use a percentage from 0 to 100 with up to four decimal places.');const [a,b='']=text.split('.');const n=Number(a)*10000+Number(b.padEnd(4,'0'));if(n>1000000)throw Error('Percentage exceeds 100.');return n;}
export function percent(n:number){return String(n/10000);}
function distance(a:Point,b:Point){const rad=Math.PI/180,x=(b[1]-a[1])*rad,y=(b[0]-a[0])*rad,h=Math.sin(x/2)**2+Math.cos(a[1]*rad)*Math.cos(b[1]*rad)*Math.sin(y/2)**2;return EARTH_RADIUS_M*2*Math.asin(Math.sqrt(Math.min(1,h)));}
// The caller has already selected this exact graph edge. This projects only
// onto its shape; it never selects or associates a nearby road or another level.
export function clickedFraction(e:Edge,p:Point):number{
 if(!edge(e)||!point(p))throw Error('Invalid road point.');
 const shape=e.shape??e.geometry,lengths=shape.slice(1).map((b,i)=>distance(shape[i],b)),total=lengths.reduce((a,b)=>a+b,0);
 let passed=0,best=Infinity,fraction=0;const scale=Math.cos(p[1]*Math.PI/180);
 for(let i=0;i<lengths.length;i++){
  const a=shape[i],b=shape[i+1],dx=(b[0]-a[0])*scale,dy=b[1]-a[1],square=dx*dx+dy*dy;
  if(square===0)continue;
  const k=Math.max(0,Math.min(1,((p[0]-a[0])*scale*dx+(p[1]-a[1])*dy)/square));
  const q:Point=[a[0]+k*(b[0]-a[0]),a[1]+k*(b[1]-a[1])],offset=distance(p,q);
  if(offset<best){best=offset;fraction=(passed+k*lengths[i])/total;}
  passed+=lengths[i];
 }
 if(!Number.isFinite(fraction)||best>50)throw Error('Choose a point within 50 metres of the loaded road feature.');
 return Math.max(0,Math.min(1000000,Math.round(fraction*1000000)));
}
export function at(e:Edge,n:number):Point{const p=e.shape??e.geometry;if(n===0)return p[0];if(n===1000000)return p.at(-1)!;const lengths=p.slice(1).map((b,i)=>distance(p[i],b));let left=n/1000000*lengths.reduce((a,b)=>a+b,0);for(let i=0;i<lengths.length;i++){if(left<=lengths[i]||i===lengths.length-1){const k=left/lengths[i];return [p[i][0]+k*(p[i+1][0]-p[i][0]),p[i][1]+k*(p[i+1][1]-p[i][1])];}left-=lengths[i];}throw Error('Invalid road geometry.');}
export function clipped(e:Edge,from:number,to:number):Point[]{if(from===to)return [at(e,from)];const p=e.shape??e.geometry,lengths=p.slice(1).map((b,i)=>distance(p[i],b)),total=lengths.reduce((a,b)=>a+b,0);let passed=0;const points:Point[]=[at(e,Math.min(from,to))];for(let i=0;i<lengths.length-1;i++){passed+=lengths[i];const n=passed/total*1000000;if(n>Math.min(from,to)&&n<Math.max(from,to))points.push(p[i+1]);}points.push(at(e,Math.max(from,to)));return from>to?points.reverse():points;}
export function selection(c:Catalog,spans:Span[],scope:string,direction:string):Selection{
 if(!spans.length||spans.length>128)throw Error('Choose 1 to 128 directed edges.');if(!['section','interval','point','whole_road'].includes(scope)||!['selected','both'].includes(direction))throw Error('Invalid road scope.');
 for(const s of spans){const e=c.edges.find(e=>e.edge_id===s.edge_id);if(!e||!ppm(s.from_ppm)||!ppm(s.to_ppm)||scope==='point'&&s.from_ppm!==s.to_ppm)throw Error('Invalid road interval.');if(scope!=='point'&&(e.forward?s.from_ppm>=s.to_ppm:s.from_ppm<=s.to_ppm))throw Error('Interval must follow the selected direction.');}
 if(scope==='point'&&spans.length!==1)throw Error('A point uses one edge.');
 const first=spans[0],last=spans.at(-1)!;return {road_id:c.road_id,scope,direction,method:'selected_edges',confidence_permille:1000,spans,anchors:[at(c.edges.find(e=>e.edge_id===first.edge_id)!,first.from_ppm),at(c.edges.find(e=>e.edge_id===last.edge_id)!,last.to_ppm)]};
}
export async function snapshot(v:any,saved=false):Promise<Snapshot>{
 if(typeof v?.document_json!=='string'||new TextEncoder().encode(v.document_json).length>65536||!pin.test(v.document_sha256))throw Error('Road selection is invalid.');
 const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(v.document_json))),n=>n.toString(16).padStart(2,'0')).join('');if(hash!==v.document_sha256)throw Error('Road selection identity mismatch.');
 const d=JSON.parse(v.document_json) as Binding;if(d.schema_version!==1||!identifier.test(d.graph_release)||!identifier.test(d.profile_release)||!pin.test(d.catalog_sha256)||!['matched','review_required'].includes(d.state)||!['point','section','interval','whole_road'].includes(d.selection?.scope)||!['selected','both'].includes(d.selection?.direction)||!['selected_edges','noisy_trace'].includes(d.selection?.method)||!Number.isInteger(d.selection?.confidence_permille)||d.selection.confidence_permille<0||d.selection.confidence_permille>1000||!Array.isArray(d.selection.anchors)||d.selection.anchors.length!==2||!d.selection.anchors.every(point)||!Array.isArray(d.bindings)||d.bindings.length<1||d.bindings.length>128||!uuid.test(d.selection?.road_id)||!Array.isArray(d.selection.spans)||d.selection.spans.length!==d.bindings.length||d.bindings.some((b,i)=>!edge(b.edge)||!ppm(b.from_ppm)||!ppm(b.to_ppm)||b.edge_id!==b.edge.edge_id||b.edge.road_id!==d.selection.road_id||b.edge_id!==d.selection.spans[i]?.edge_id||b.from_ppm!==d.selection.spans[i]?.from_ppm||b.to_ppm!==d.selection.spans[i]?.to_ppm))throw Error('Road selection is invalid.');
 if(saved&&(!uuid.test(v.id)||!Number.isSafeInteger(v.revision)||v.revision<1||v.etag!==`"road:${v.id}:${v.revision}"`))throw Error('Saved road identity is invalid.');return {...v,binding:d};
}
export class Failure extends Error {status:number;constructor(status:number,code:string){super(code);this.status=status;}}
export async function request(path:string,signal:AbortSignal,body?:string,key?:string,csrf?:string){if(body&&(!csrf||csrf.length!==43))throw Error('Sign in again before saving.');const response=await fetch(new URL('api/v1/roads/'+path,new URL(import.meta.env.BASE_URL,location.origin)),{signal,cache:'no-store',credentials:'same-origin',method:body?'POST':'GET',body,headers:body?{'X-CSRF-Token':csrf!,'Content-Type':'application/json',...(key?{'Idempotency-Key':key}:{})}:undefined});if([401,403,404].includes(response.status)){void response.body?.cancel().catch(()=>{});throw new Failure(response.status,'Road selection access is unavailable.');}const raw=await boundedResponse(response,signal,1024*1024);let value;try{value=JSON.parse(raw);}catch{throw Error('Road selection is unavailable.');}if(!response.ok)throw new Failure(response.status,typeof value.code==='string'?value.code:'Road selection is unavailable.');return value;}
