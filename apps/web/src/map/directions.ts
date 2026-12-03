import type {ReleaseClient} from './release';
import {ReleaseError} from './release';
import {coordinate} from './model';
export type Stop={lon:number;lat:number};
export type Mode='car'|'truck'|'bicycle'|'pedestrian';
export type RouteCapabilities={scope?:'country_development'|'regional_development'|'inactive_synthetic_validated_profiles';alternatives_supported?:false;graph_release:string;coverage_snapshot:string;profile_gate:string;production_admitted:false;eta_model:'static_model';live_traffic:false;departure_time:false;modes:{profile:string;available:boolean;reason:string}[];ferry_exclusion:boolean};
export type RouteRequest={routing_scope?:'country_development';alternatives?:false;locations:Stop[];profile:Mode;graph_release:string;coverage_snapshot:string;profile_gate:string;exclude_ferries:boolean;vehicle?:{height_m:number;width_m:number;length_m:number;weight_kg:number}};
export type Maneuver={instruction:string;begin_shape_index:number;end_shape_index:number;distance_m:number;duration_s:number};
export type Direction={id:string;computed_at_utc:string;graph_release:string;profile_release:string;profile:string;eta_model:string;production_admitted:boolean;coverage_validated:boolean;requested_locations:{lon:number;lat:number}[];distance_m:number;duration_s:number;legs:{index:number;coordinates:[number,number][];distance_m:number;duration_s:number;maneuvers:Maneuver[]}[];maneuver_modes:{travel_mode:string;travel_type:string}[][];edge_walks:{edge_id:string;osm_way_id:string;forward:boolean;begin_shape_index:number;end_shape_index:number}[][]};
export type DirectionSet={id:string;routes:Direction[];coverage_snapshot:string;coverage_source_release_id:string;profile_gate:string;alternatives_supported:boolean;save_selection?:string;road_inspection?:number[]};
const hash=(v:unknown)=>typeof v==='string'&&/^sha256:[a-f0-9]{64}$/.test(v);
const finite=(v:unknown):v is number=>typeof v==='number'&&Number.isFinite(v)&&v>=0;
const invalid=()=>Error('The route response is inconsistent. Check availability and calculate again.');
export function checkRouteCapabilities(c:RouteCapabilities){try{return checkedCapabilities(c);}catch{throw invalid();}}
function checkedCapabilities(c:RouteCapabilities){
 if(!c||c.production_admitted!==false||c.eta_model!=='static_model'||c.live_traffic!==false||c.departure_time!==false||typeof c.ferry_exclusion!=='boolean'||!Array.isArray(c.modes)||c.modes.length>8||new Set(c.modes.map(m=>m.profile)).size!==c.modes.length||c.modes.some(m=>typeof m.available!=='boolean'||typeof m.profile!=='string'||m.available&&!['car','truck','bicycle','pedestrian'].includes(m.profile)))throw invalid();
 if(c.scope!==undefined&&!['country_development','regional_development','inactive_synthetic_validated_profiles'].includes(c.scope)||['regional_development','country_development'].includes(c.scope??'')&&c.alternatives_supported!==false)throw invalid();
 if(c.modes.some(m=>m.available)&&(!hash(c.graph_release)||!hash(c.coverage_snapshot)||!hash(c.profile_gate)))throw invalid();
 return c;
}
export function routeInputs(rows:[string,string][],profile:Mode,vehicle:string[]):Pick<RouteRequest,'locations'|'vehicle'>{
 if(rows.length<2||rows.length>16)throw Error('Use 2 to 16 stops, in visit order.');
 const locations=rows.map((row,i)=>{if(row.some(value=>!value.trim()))throw Error('Stop '+(i+1)+' needs a longitude and latitude. Enter both or use Pick on map.');const [lon,lat]=coordinate(...row);return {lon,lat};});
 if(locations.some((p,i)=>i>0&&p.lon===locations[i-1].lon&&p.lat===locations[i-1].lat))throw Error('Adjacent stops must differ. Move a stop to calculate a route.');
 const q:Pick<RouteRequest,'locations'|'vehicle'>={locations};
 if(profile==='truck'){
  const limits=[[.1,10],[.1,5],[.1,30],[100,100000]];
  if(vehicle.length!==4||vehicle.some((s,i)=>!/^\d+(?:\.\d{1,2})?$/.test(s)||!Number.isFinite(Number(s))||Number(s)<limits[i][0]||Number(s)>limits[i][1]||i===3&&Number(s)%10!==0))throw Error('Truck needs height 0.1–10 m, width 0.1–5 m, length 0.1–30 m (0.01 m steps), and weight 100–100000 kg (10 kg steps).');
  const [height_m,width_m,length_m,weight_kg]=vehicle.map(Number);q.vehicle={height_m,width_m,length_m,weight_kg};
 }return q;
}
export function routeRequest(rows:[string,string][],profile:Mode,c:RouteCapabilities,ferry:boolean,vehicle:string[]):RouteRequest{
 const input=routeInputs(rows,profile,vehicle);
 if(!c.modes.some(m=>m.profile===profile&&m.available))throw Error('This travel mode is unavailable. Check availability.');
 return {...input,...(c.scope==='country_development'?{routing_scope:'country_development' as const}:{}),profile,graph_release:c.graph_release,coverage_snapshot:c.coverage_snapshot,profile_gate:c.profile_gate,exclude_ferries:ferry,...(['regional_development','country_development'].includes(c.scope??'')?{alternatives:false as const}:{})};
}
export function checkDirections(s:DirectionSet,q:RouteRequest){try{return checkedDirections(s,q);}catch{throw invalid();}}
function checkedDirections(s:DirectionSet,q:RouteRequest){
 if(s?.save_selection!==undefined&&!/^[a-f0-9]{64}$/.test(s.save_selection))throw invalid();
 if(!s||!hash(s.id)||s.coverage_snapshot!==q.coverage_snapshot||s.profile_gate!==q.profile_gate||typeof s.coverage_source_release_id!=='string'||!/^\w{8}-\w{4}-4\w{3}-[89ab]\w{3}-\w{12}$/.test(s.coverage_source_release_id)||s.alternatives_supported!==(q.locations.length===2&&q.alternatives!==false)||!Array.isArray(s.routes)||s.routes.length<1||s.routes.length>(q.locations.length===2&&q.alternatives!==false?3:1)||new Set(s.routes.map(r=>r.id)).size!==s.routes.length)throw invalid();
 if(s.road_inspection!==undefined){
  const alternatives=s.road_inspection;
  if(!s.save_selection||!Array.isArray(alternatives)||alternatives.length<1||
     alternatives.length>s.routes.length||new Set(alternatives).size!==alternatives.length||
     alternatives.some(index=>!Number.isInteger(index)||index<0||index>=s.routes.length))throw invalid();
 }
 for(const r of s.routes){
  if(!hash(r.id)||!hash(r.profile_release)||r.graph_release!==q.graph_release||r.profile!==q.profile||r.eta_model!=='static_model'||r.production_admitted!==false||r.coverage_validated!==true||!finite(r.distance_m)||!finite(r.duration_s)||!Array.isArray(r.requested_locations)||r.requested_locations.length!==q.locations.length||r.requested_locations.some((p,i)=>p.lon!==q.locations[i].lon||p.lat!==q.locations[i].lat)||!Array.isArray(r.legs)||r.legs.length!==q.locations.length-1||r.maneuver_modes?.length!==r.legs.length||r.edge_walks?.length!==r.legs.length)throw invalid();
  let vertices=0,metres=0,seconds=0;
  for(const [i,l] of r.legs.entries()){
   if(l.index!==i||!finite(l.distance_m)||!finite(l.duration_s)||!Array.isArray(l.coordinates)||l.coordinates.length<2||!Array.isArray(l.maneuvers)||l.maneuvers.length<1||l.maneuvers.length>1000||r.maneuver_modes[i]?.length!==l.maneuvers.length)throw invalid();
   for(const p of l.coordinates){if(!Array.isArray(p)||p.length!==2||!p.every(Number.isFinite)||Math.abs(p[0])>180||Math.abs(p[1])>90||++vertices>(q.routing_scope==='country_development'?32000:1000))throw invalid();}
   let end=0,md=0,mt=0;for(const [j,m] of l.maneuvers.entries()){
    const mode=r.maneuver_modes[i][j];const expected={car:['drive','car'],truck:['drive','truck'],bicycle:['bicycle','hybrid'],pedestrian:['pedestrian','foot']}[q.profile];
    if(!m||typeof m.instruction!=='string'||!m.instruction||m.instruction.length>1024||!Number.isInteger(m.begin_shape_index)||m.begin_shape_index!==end||!Number.isInteger(m.end_shape_index)||m.end_shape_index<end||m.end_shape_index>=l.coordinates.length||!finite(m.distance_m)||!finite(m.duration_s)||!mode||!(mode.travel_mode===expected[0]&&mode.travel_type===expected[1]||q.profile==='bicycle'&&mode.travel_mode==='pedestrian'&&mode.travel_type==='foot'))throw invalid();end=m.end_shape_index;md+=m.distance_m;mt+=m.duration_s;
   }if(end!==l.coordinates.length-1||Math.abs(md-l.distance_m)>l.maneuvers.length+1||Math.abs(mt-l.duration_s)>.01*(l.maneuvers.length+1))throw invalid();
   const edges=r.edge_walks[i];if(!Array.isArray(edges)||!edges.length||edges.length>(q.routing_scope==='country_development'?32000:1000)||edges.some(e=>!e||!/^\d{1,20}$/.test(e.edge_id)||!/^\d{1,20}$/.test(e.osm_way_id)||typeof e.forward!=='boolean'||!Number.isInteger(e.begin_shape_index)||!Number.isInteger(e.end_shape_index)||e.begin_shape_index<0||e.end_shape_index<=e.begin_shape_index||e.end_shape_index>=l.coordinates.length))throw invalid();
   metres+=l.distance_m;seconds+=l.duration_s;
  }if(Math.abs(metres-r.distance_m)>r.legs.length+1||Math.abs(seconds-r.duration_s)>.01*(r.legs.length+1))throw invalid();
 }return s;
}
const messages:Record<string,string>={PATH_VERIFICATION_UNAVAILABLE:'The engine could not verify this directed path. Move a stop or try a longer route.',LOCATIONS_TOO_CLOSE:'Adjacent stops must be more than 5 metres apart for verified directions.',NO_ROUTE:'No connected route was found. Try different stops.',OUT_OF_COVERAGE:'A stop, snapped point or route leaves supported coverage.',IDENTICAL_LOCATIONS:'Adjacent stops must differ.',ROUTE_ACCESS_REJECTED:'Mapped access restrictions block this route. Try a public-road point near the start or destination.',RELEASE_MISMATCH:'Routing data changed. Check availability and calculate again.',ROUTING_BUSY:'Routing is busy. Try again shortly.',GRAPH_UNAVAILABLE:'The routing engine is unavailable. Try again.',COVERAGE_UNAVAILABLE:'Route coverage checks are unavailable. Try again.',PROFILE_UNAVAILABLE:'This travel mode is unavailable.',CAPABILITY_UNAVAILABLE:'This routing option is unavailable.',MALFORMED_REQUEST:'Check the stops and vehicle dimensions.',TOO_COMPLEX:'This route is too long to show in full. Add a stop part way or choose closer stops.',NO_NEARBY_ROAD:'A stop is more than 50 metres from a road. Move it onto or next to a road.'};
Object.assign(messages,{RELEASE_UNAVAILABLE:'Map services are temporarily unavailable. Wait a moment, then calculate again.',RELEASE_RELOAD_REQUIRED:'This map release has expired or changed. Reload the current map, then calculate again.',RELEASE_CONTEXT_MISMATCH:'The map response could not be verified. Reload the current map, then calculate again.'});
export async function directionRequest<T>(path:string,signal:AbortSignal,body?:RouteRequest,release?:ReleaseClient):Promise<T>{
 let response:Response;
 try{response=release?await release.fetch('graph',path,signal,body):await fetch(import.meta.env.BASE_URL+'api/v1/routes/'+path,{method:body?'POST':'GET',signal,credentials:'omit',cache:'no-store',headers:{Accept:'application/json',...(body?{'Content-Type':'application/json'}:{})},...(body?{body:JSON.stringify(body)}:{})});}
 catch(error){if(error instanceof ReleaseError&&messages[error.code])throw Error(messages[error.code]);throw error;}
 const reader=response.body?.getReader();if(!reader)throw invalid();const parts:Uint8Array[]=[];let size=0;
 try{for(;;){const {value,done}=await reader.read();if(done)break;if((size+=value.length)>(body?.routing_scope==='country_development'?2097152:1048576))throw Error('The route exceeds the display budget. Use fewer stops.');parts.push(value);}}catch(e){await reader.cancel();throw e;}finally{reader.releaseLock();}
 const raw=new Uint8Array(size);let offset=0;for(const part of parts){raw.set(part,offset);offset+=part.length;}
 let value;try{value=JSON.parse(new TextDecoder().decode(raw));}catch{throw invalid();}
 if(!response.ok)throw Error(messages[value?.error?.code]??'Directions are unavailable. Check availability and try again.');return value as T;
}
export const routeDistance=(m:number)=>m>=1000?(m/1000).toFixed(2)+' km':m.toFixed(0)+' m';
export const routeTime=(s:number)=>s<60?Math.ceil(s)+' sec':Math.ceil(s/60)+' min';
