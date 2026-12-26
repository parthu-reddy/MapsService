import type {ReleaseClient} from './release';
import {ReleaseError,retryAfter} from './release';
import {coordinate} from './model';
import {COPY} from '../shell/copy';
import {sendOnline} from '../online';
/** `heading` is the way a car is driving there, in whole degrees from north. Only the first stop may have one. */
export type Stop={lon:number;lat:number;heading?:number};
/** Why no route came, in the words of the page. `code` and `after` (seconds to wait) are for code that decides what to do next. */
export class RouteError extends Error{
 readonly code:string;readonly after:number;
 constructor(message:string,code:string,after=0){super(message);this.code=code;this.after=after;}
}
export type Mode='car'|'truck'|'bicycle'|'pedestrian';
export type RouteCapabilities={scope?:'country_development'|'regional_development'|'inactive_synthetic_validated_profiles';alternatives_supported?:boolean;graph_release:string;coverage_snapshot:string;profile_gate:string;production_admitted:false;eta_model:'static_model';live_traffic:false;departure_time:false;modes:{profile:string;available:boolean;reason:string}[];ferry_exclusion:boolean};
export type RouteRequest={routing_scope?:'country_development';alternatives?:boolean;locations:Stop[];profile:Mode;graph_release:string;coverage_snapshot:string;profile_gate:string;exclude_ferries:boolean;vehicle?:{height_m:number;width_m:number;length_m:number;weight_kg:number}};
export const MANEUVER_TYPES=['none','start','start_right','start_left','destination','destination_right','destination_left','becomes','continue','slight_right','right','sharp_right','u_turn_right','u_turn_left','sharp_left','left','slight_left','ramp_straight','ramp_right','ramp_left','exit_right','exit_left','stay_straight','stay_right','stay_left','merge','roundabout_enter','roundabout_exit','ferry_enter','ferry_exit','transit','transit_transfer','transit_remain_on','transit_connection_start','transit_connection_transfer','transit_connection_destination','post_transit_connection_destination','merge_right','merge_left','elevator_enter','steps_enter','escalator_enter','building_enter','building_exit','level_change','park_vehicle'] as const;
export type ManeuverType=typeof MANEUVER_TYPES[number];
export type Maneuver={type:ManeuverType;street_names:string[];roundabout_exit_count?:number;instruction:string;say_ahead?:string;say_now?:string;say_after?:string;begin_shape_index:number;end_shape_index:number;distance_m:number;duration_s:number};
export type Direction={id:string;computed_at_utc:string;graph_release:string;profile_release:string;profile:string;eta_model:string;production_admitted:boolean;coverage_validated:boolean;requested_locations:{lon:number;lat:number}[];summary:{via:string[]};distance_m:number;duration_s:number;legs:{index:number;coordinates:[number,number][];distance_m:number;duration_s:number;maneuvers:Maneuver[]}[];maneuver_modes:{travel_mode:string;travel_type:string}[][];edge_walks:{edge_id:string;osm_way_id:string;forward:boolean;begin_shape_index:number;end_shape_index:number}[][]};
export type DirectionSet={id:string;routes:Direction[];coverage_snapshot:string;coverage_source_release_id:string;profile_gate:string;alternatives_supported:boolean;save_selection?:string;road_inspection?:number[]};
const hash=(v:unknown)=>typeof v==='string'&&/^sha256:[a-f0-9]{64}$/.test(v);
const finite=(v:unknown):v is number=>typeof v==='number'&&Number.isFinite(v)&&v>=0;
const invalid=()=>Error(COPY.route.inconsistent);
const streetName=(v:unknown):v is string=>typeof v==='string'&&v!==''&&new TextEncoder().encode(v).length<=256;
export function checkRouteCapabilities(c:RouteCapabilities){try{return checkedCapabilities(c);}catch{throw invalid();}}
function checkedCapabilities(c:RouteCapabilities){
 if(!c||c.production_admitted!==false||c.eta_model!=='static_model'||c.live_traffic!==false||c.departure_time!==false||typeof c.ferry_exclusion!=='boolean'||!Array.isArray(c.modes)||c.modes.length>8||new Set(c.modes.map(m=>m.profile)).size!==c.modes.length||c.modes.some(m=>typeof m.available!=='boolean'||typeof m.profile!=='string'||m.available&&!['car','truck','bicycle','pedestrian'].includes(m.profile)))throw invalid();
 if(c.scope!==undefined&&!['country_development','regional_development','inactive_synthetic_validated_profiles'].includes(c.scope)||c.scope==='regional_development'&&c.alternatives_supported!==false||c.scope==='country_development'&&c.alternatives_supported!==true)throw invalid();
 if(c.modes.some(m=>m.available)&&(!hash(c.graph_release)||!hash(c.coverage_snapshot)||!hash(c.profile_gate)))throw invalid();
 return c;
}
export function routeInputs(rows:[string,string][],profile:Mode,vehicle:string[]):Pick<RouteRequest,'locations'|'vehicle'>{
 if(rows.length<2||rows.length>16)throw Error('Use 2 to 16 stops, in visit order.');
 const locations=rows.map((row,i)=>{if(row.some(value=>!value.trim()))throw Error('Stop '+(i+1)+' needs a longitude and latitude. Enter both or use Pick on map.');const [lon,lat]=coordinate(...row);return {lon,lat};});
 if(locations.some((p,i)=>i>0&&p.lon===locations[i-1].lon&&p.lat===locations[i-1].lat))throw Error(COPY.route.sameStop);
 const q:Pick<RouteRequest,'locations'|'vehicle'>={locations};
 if(profile==='truck'){
  const limits=[[.1,10],[.1,5],[.1,30],[100,100000]];
  if(vehicle.length!==4||vehicle.some((s,i)=>!/^\d+(?:\.\d{1,2})?$/.test(s)||!Number.isFinite(Number(s))||Number(s)<limits[i][0]||Number(s)>limits[i][1]||i===3&&Number(s)%10!==0))throw Error('Truck needs height 0.1–10 m, width 0.1–5 m, length 0.1–30 m (0.01 m steps), and weight 100–100000 kg (10 kg steps).');
  const [height_m,width_m,length_m,weight_kg]=vehicle.map(Number);q.vehicle={height_m,width_m,length_m,weight_kg};
 }return q;
}
export function routeRequest(rows:[string,string][],profile:Mode,c:RouteCapabilities,ferry:boolean,vehicle:string[]):RouteRequest{
 const input=routeInputs(rows,profile,vehicle);
 if(!c.modes.some(m=>m.profile===profile&&m.available))throw Error(COPY.route.modeCheck);
 return {...input,...(c.scope==='country_development'?{routing_scope:'country_development' as const}:{}),profile,graph_release:c.graph_release,coverage_snapshot:c.coverage_snapshot,profile_gate:c.profile_gate,exclude_ferries:ferry,...(['regional_development','country_development'].includes(c.scope??'')?{alternatives:c.scope==='country_development'&&input.locations.length===2}:{})};
}
/** The request of a trip's route again, from where the car is now to the stops after the first, and for one route only. */
export function renewedRequest(q:RouteRequest,[lon,lat]:[number,number],heading:number|null):RouteRequest{
 return {...q,...(q.alternatives===undefined?{}:{alternatives:false}),locations:[{lon,lat,...(heading===null?{}:{heading})},...q.locations.slice(1)]};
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
  let vertices=0,metres=0,seconds=0;const streets=new Set<string>();
  for(const [i,l] of r.legs.entries()){
   if(l.index!==i||!finite(l.distance_m)||!finite(l.duration_s)||!Array.isArray(l.coordinates)||l.coordinates.length<2||!Array.isArray(l.maneuvers)||l.maneuvers.length<1||l.maneuvers.length>1000||r.maneuver_modes[i]?.length!==l.maneuvers.length)throw invalid();
   for(const p of l.coordinates){if(!Array.isArray(p)||p.length!==2||!p.every(Number.isFinite)||Math.abs(p[0])>180||Math.abs(p[1])>90||++vertices>(q.routing_scope==='country_development'?32000:1000))throw invalid();}
   let end=0,md=0,mt=0;for(const [j,m] of l.maneuvers.entries()){
    const mode=r.maneuver_modes[i][j];const expected={car:['drive','car'],truck:['drive','truck'],bicycle:['bicycle','hybrid'],pedestrian:['pedestrian','foot']}[q.profile];
    if(!m||!(MANEUVER_TYPES as readonly unknown[]).includes(m.type)||!Array.isArray(m.street_names)||m.street_names.length>4||!m.street_names.every(streetName)||m.roundabout_exit_count!==undefined&&(!Number.isInteger(m.roundabout_exit_count)||m.roundabout_exit_count<1||m.roundabout_exit_count>99)||typeof m.instruction!=='string'||!m.instruction||m.instruction.length>1024||[m.say_ahead,m.say_now,m.say_after].some(text=>text!==undefined&&(typeof text!=='string'||!text||text.length>512))||!Number.isInteger(m.begin_shape_index)||m.begin_shape_index!==end||!Number.isInteger(m.end_shape_index)||m.end_shape_index<end||m.end_shape_index>=l.coordinates.length||!finite(m.distance_m)||!finite(m.duration_s)||!mode||!(mode.travel_mode===expected[0]&&mode.travel_type===expected[1]||q.profile==='bicycle'&&mode.travel_mode==='pedestrian'&&mode.travel_type==='foot'))throw invalid();for(const name of m.street_names)streets.add(name);end=m.end_shape_index;md+=m.distance_m;mt+=m.duration_s;
   }if(end!==l.coordinates.length-1||Math.abs(md-l.distance_m)>l.maneuvers.length+1||Math.abs(mt-l.duration_s)>.01*(l.maneuvers.length+1))throw invalid();
   const edges=r.edge_walks[i];if(!Array.isArray(edges)||!edges.length||edges.length>(q.routing_scope==='country_development'?32000:1000)||edges.some(e=>!e||!/^\d{1,20}$/.test(e.edge_id)||!/^\d{1,20}$/.test(e.osm_way_id)||typeof e.forward!=='boolean'||!Number.isInteger(e.begin_shape_index)||!Number.isInteger(e.end_shape_index)||e.begin_shape_index<0||e.end_shape_index<=e.begin_shape_index||e.end_shape_index>=l.coordinates.length))throw invalid();
   metres+=l.distance_m;seconds+=l.duration_s;
  }if(Math.abs(metres-r.distance_m)>r.legs.length+1||Math.abs(seconds-r.duration_s)>.01*(r.legs.length+1))throw invalid();
  const via=r.summary?.via;if(!Array.isArray(via)||via.length>2||new Set(via).size!==via.length||via.some(name=>!streets.has(name)))throw invalid();
 }return s;
}
const messages:Record<string,string>={PATH_VERIFICATION_UNAVAILABLE:COPY.route.unverified,LOCATIONS_TOO_CLOSE:COPY.route.tooNear,NO_ROUTE:COPY.route.none,OUT_OF_COVERAGE:COPY.route.outside,IDENTICAL_LOCATIONS:COPY.route.same,ROUTE_ACCESS_REJECTED:COPY.route.blocked,RELEASE_MISMATCH:COPY.route.dataMoved,ROUTING_BUSY:COPY.route.busy,GRAPH_UNAVAILABLE:COPY.route.engineDown,COVERAGE_UNAVAILABLE:COPY.route.coverageDown,PROFILE_UNAVAILABLE:COPY.route.mode,CAPABILITY_UNAVAILABLE:COPY.route.option,MALFORMED_REQUEST:'Check the stops and vehicle dimensions.',TOO_COMPLEX:COPY.route.tooLong,NO_NEARBY_ROAD:COPY.route.offRoad};
Object.assign(messages,{RELEASE_UNAVAILABLE:COPY.route.mapsDown,RELEASE_BUSY:COPY.route.busy,RELEASE_RELOAD_REQUIRED:COPY.route.reload,RELEASE_CONTEXT_MISMATCH:COPY.route.unsure});
export async function directionRequest<T>(path:string,signal:AbortSignal,body?:RouteRequest,release?:ReleaseClient):Promise<T>{
 let response:Response;
 try{response=release?await release.fetch('graph',path,signal,body):await sendOnline(()=>fetch(import.meta.env.BASE_URL+'api/v1/routes/'+path,{method:body?'POST':'GET',signal,credentials:'omit',cache:'no-store',headers:{Accept:'application/json',...(body?{'Content-Type':'application/json'}:{})},...(body?{body:JSON.stringify(body)}:{})}),signal);}
 catch(error){if(error instanceof ReleaseError&&messages[error.code])throw new RouteError(messages[error.code],error.code,error.after);throw error;}
 const reader=response.body?.getReader();if(!reader)throw invalid();const parts:Uint8Array[]=[];let size=0;
 try{for(;;){const {value,done}=await reader.read();if(done)break;if((size+=value.length)>(body?.routing_scope==='country_development'?2097152:1048576))throw Error(COPY.route.tooMuch);parts.push(value);}}catch(e){await reader.cancel();throw e;}finally{reader.releaseLock();}
 const raw=new Uint8Array(size);let offset=0;for(const part of parts){raw.set(part,offset);offset+=part.length;}
 let value;try{value=JSON.parse(new TextDecoder().decode(raw));}catch{throw invalid();}
 if(!response.ok){const code=value?.error?.code;throw new RouteError(messages[code]??COPY.route.unavailableTry,messages[code]?code:'HTTP_'+response.status,retryAfter(response));}
 return value as T;
}
export const routeDistance=(m:number)=>m>=1000?(m/1000).toFixed(2)+' km':m.toFixed(0)+' m';
export function routeTime(s:number){
 if(s<60)return Math.ceil(s)+' sec';
 const minutes=Math.ceil(s/60),rest=minutes%60;
 return minutes<60?minutes+' min':(minutes-rest)/60+' hr'+(rest?' '+rest+' min':'');
}
