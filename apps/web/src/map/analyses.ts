import type {DirectionSet,RouteRequest} from './directions';
import {boundedResponse} from '../net/read-bounded';
export type RouteSelection={set:DirectionSet;alternative:number;request?:RouteRequest};
export type AnalysisKind='matrix'|'optimise'|'isochrones'|'match'|'elevation';
export const ANALYSES:AnalysisKind[]=['matrix','optimise','isochrones','match','elevation'];
export const analysisNames:Record<AnalysisKind,string>={matrix:'Distance and time matrix',optimise:'Stop ordering',isochrones:'Reachable contours',match:'Trace matching',elevation:'Route elevation profile'};
export const analysisBudgets:Record<AnalysisKind,number>={matrix:22000,optimise:22000,isochrones:12000,match:10000,elevation:3000};
type ObjectValue=Record<string,any>;
const object=(v:unknown):ObjectValue=>{if(!v||typeof v!=='object'||Array.isArray(v))throw invalid();return v as ObjectValue;};
const hash=(v:unknown)=>typeof v==='string'&&/^sha256:[a-f0-9]{64}$/.test(v);
const positive=(v:unknown):v is number=>typeof v==='number'&&Number.isFinite(v)&&v>=0;
const point=(v:unknown):v is [number,number]=>Array.isArray(v)&&v.length===2&&v.every(x=>typeof x==='number'&&Number.isFinite(x))&&Math.abs(v[0])<=180&&Math.abs(v[1])<=90;
const invalid=()=>Error('The analysis response could not be verified. Check availability and calculate again.');
export type AnalysisCaps={graph_release:string;profile_gate:string;coverage_snapshot:string;features:Record<AnalysisKind,{available:boolean;reason:string;deadline_ms:number}>;elevation_dem?:{synthetic:true;source:string;date:string;resolution_m:number;vertical_datum:string;dem_release:string}};
export function analysisCapabilities(value:unknown):AnalysisCaps{
 const v=object(value);
 if(!hash(v.graph_release)||!hash(v.profile_gate)||!hash(v.coverage_snapshot)||v.production_admitted!==false||v.live_traffic!==false||v.transit!==false||v.fleet_optimisation!==false)throw invalid();
 const features=object(v.features);
 for(const name of ANALYSES){const f=object(features[name]);if(typeof f.available!=='boolean'||typeof f.reason!=='string'||f.reason.length>128||f.deadline_ms!==analysisBudgets[name]-(name==='elevation'?1000:2000)||f.max_concurrent_requests!==1||f.max_queued_requests!==0)throw invalid();}
 if(features.elevation.available){const dem=object(v.elevation_dem);if(dem.synthetic!==true||!hash(dem.dem_release)||!positive(dem.resolution_m)||dem.resolution_m<1||['source','date','vertical_datum'].some(k=>typeof dem[k]!=='string'||!dem[k]||dem[k].length>200))throw invalid();}
 return v as AnalysisCaps;
}
export type AnalysisOptions={metric:'time_s'|'distance_m';cutoffs:string;policy:'fixed_start_fixed_end'|'fixed_start_roundtrip';spacing:string;unit:'m'|'ft'};
export function analysisInput(kind:AnalysisKind,selected:RouteSelection|null,caps:AnalysisCaps,options:AnalysisOptions):ObjectValue{
 const q=selected?.request,route=selected?.set.routes[selected.alternative];
 if(!q||!route)throw Error('Calculate directions first. Analyses reuse those stops, travel options and selected path.');
 if(!caps.features[kind].available)throw Error('This analysis is currently unavailable. Check availability again.');
 if(q.graph_release!==caps.graph_release||q.profile_gate!==caps.profile_gate||q.coverage_snapshot!==caps.coverage_snapshot||route.graph_release!==caps.graph_release)throw Error('Routing data changed. Calculate directions again.');
 const geometry=route.legs.flatMap((leg,i)=>i?leg.coordinates.slice(1):leg.coordinates);
 if(geometry.length<2||geometry.length>1000||!geometry.every(point))throw invalid();
 if(kind==='elevation'){
  const spacing=Number(options.spacing);if(!options.spacing.trim()||!Number.isFinite(spacing)||spacing<Math.max(10,caps.elevation_dem?.resolution_m??Infinity)||spacing>10000)throw Error('Use sample spacing from the disclosed DEM resolution to 10000 metres.');
  return {graph_release:q.graph_release,geometry,spacing_m:spacing,elevation_unit:options.unit,interpolation:'none',dem_release:caps.elevation_dem!.dem_release};
 }
 const base={profile:q.profile,...(q.vehicle?{vehicle:q.vehicle}:{}),exclude_ferries:q.exclude_ferries,graph_release:q.graph_release,profile_release:route.profile_release,profile_gate:q.profile_gate,coverage_snapshot:q.coverage_snapshot};
 if(kind==='matrix')return {...base,sources:q.locations,targets:q.locations};
 if(kind==='optimise'){if(q.locations.length>10)throw Error('Stop ordering supports 2 to 10 stop occurrences.');return {...base,stops:q.locations,endpoint_policy:options.policy};}
 if(kind==='match')return {...base,trace:geometry.map(([lon,lat])=>({lon,lat}))};
 const cutoffs=options.cutoffs.split(',').map(x=>x.trim()?Number(x):NaN),max=options.metric==='time_s'?3600:20000;
 if(cutoffs.length<1||cutoffs.length>4||cutoffs.some((n,i)=>!Number.isFinite(n)||n<=0||n>max||i>0&&n<=cutoffs[i-1]))throw Error('Enter 1 to 4 increasing contour cutoffs, within 3600 seconds or 20000 metres.');
 return {...base,origin:q.locations[0],metric:options.metric,cutoffs};
}
export type AnalysisView={kind:AnalysisKind;id:string;summary:string;matrix?:{status:string;distance_m:number|null;duration_s:number|null}[][];order?:number[];contours?:GeoJSON.Feature[];line?:[number,number][];samples?:{chainage_m:number;elevation:number|null;status:string}[];dem?:AnalysisCaps['elevation_dem'];unit?:string};
export function analysisResult(kind:AnalysisKind,value:unknown,q:ObjectValue):AnalysisView{
 const envelope=object(value),v=object(envelope.data);
 if(!hash(envelope.id)||envelope.graph_release!==q.graph_release||envelope.scope!=='inactive_owned_synthetic_analysis'||kind!=='elevation'&&(envelope.profile_release!==q.profile_release||envelope.profile_gate!==q.profile_gate||envelope.coverage_snapshot!==q.coverage_snapshot))throw invalid();
 const result:AnalysisView={kind,id:envelope.id,summary:''};
 if(kind==='matrix'){
  if(JSON.stringify(v.sources)!==JSON.stringify(q.sources)||JSON.stringify(v.targets)!==JSON.stringify(q.targets)||!Array.isArray(v.cells)||v.cells.length!==q.sources.length)throw invalid();
  result.matrix=v.cells.map((row:unknown,i:number)=>{if(!Array.isArray(row)||row.length!==q.targets.length)throw invalid();return row.map((cell:unknown,j:number)=>{const c=object(cell);if(c.source_index!==i||c.target_index!==j||!['OK','IDENTITY_NO_TRAVEL','UNREACHABLE','OUT_OF_COVERAGE_PATH','ACCESS_REJECTED'].includes(c.status))throw invalid();const known=['OK','IDENTITY_NO_TRAVEL'].includes(c.status);if(known?(!positive(c.distance_m)||!positive(c.duration_s)):c.distance_m!==null||c.duration_s!==null)throw invalid();return {status:c.status,distance_m:c.distance_m,duration_s:c.duration_s};});});
  result.summary='Matrix ready. Rows are source stops; columns are destination stops. Static metres and seconds.';
 }else if(kind==='optimise'){
  const n=q.stops.length,round=q.endpoint_policy==='fixed_start_roundtrip',order=v.order;
  if(!Array.isArray(order)||order.length!==n+(round?1:0)||order[0]!==0||order[order.length-1]!== (round?0:n-1)||new Set(order.slice(0,round?-1:undefined)).size!==n||order.some(i=>!Number.isInteger(i)||i<0||i>=n)||v.endpoint_policy!==q.endpoint_policy||v.fleet_optimisation!==false||v.elapsed_time_eta!==false||!positive(v.distance_m)||!positive(v.duration_s))throw invalid();
  result.order=order.map(i=>i+1);result.summary=`Stop order ready. ${Math.round(v.distance_m)} metres; ${Math.round(v.duration_s)} static seconds. Repeated stops remain separate occurrences.`;
 }else if(kind==='match'){
  if(v.quality!=='approximate_match_ambiguity_possible'||v.durable_road_binding!==false||!Array.isArray(v.geometry)||v.geometry.length<2||v.geometry.length>1000||!v.geometry.every(point)||!Array.isArray(v.input)||v.input.length!==q.trace.length)throw invalid();
  result.line=v.geometry;result.summary='Trace match ready. Approximate match; ambiguity is possible. This does not create a durable road binding.';
 }else if(kind==='isochrones'){
  if(v.metric!==q.metric||JSON.stringify(v.cutoffs)!==JSON.stringify(q.cutoffs)||!Array.isArray(v.contours)||v.contours.length!==q.cutoffs.length||!Number.isInteger(v.expanded_edges_checked)||v.expanded_edges_checked<0||v.expanded_edges_checked>128)throw invalid();
  let vertices=0;
  result.contours=v.contours.map((raw:unknown)=>{const f=object(raw),g=object(f.geometry);if(f.type!=='Feature'||!['Polygon','MultiPolygon'].includes(g.type)||!Array.isArray(g.coordinates))throw invalid();const polygons=g.type==='Polygon'?[g.coordinates]:g.coordinates;
   for(const rings of polygons){if(!Array.isArray(rings)||!rings.length)throw invalid();for(const ring of rings){if(!Array.isArray(ring)||ring.length<4||!ring.every(point)||JSON.stringify(ring[0])!==JSON.stringify(ring[ring.length-1])||(vertices+=ring.length)>4000)throw invalid();}}
   return {type:'Feature',properties:{},geometry:{type:g.type,coordinates:g.coordinates}} as GeoJSON.Feature;
  });result.summary=`Contours ready. ${v.contours.length} native estimates; all ${v.expanded_edges_checked} expanded edges checked. Contours are approximate boundaries, not exact pointwise reachability.`;
 }else{
  const dem=object(v.dem);if(dem.synthetic!==true||dem.dem_release!==q.dem_release||v.graph_release!==q.graph_release||v.elevation_unit!==q.elevation_unit||v.interpolation!=='none'||!positive(v.length_m)||v.length_m>100000||!Array.isArray(v.samples)||v.samples.length<2||v.samples.length>5000)throw invalid();
  result.samples=v.samples.map((raw:unknown,i:number)=>{const s=object(raw);if(!point(s.position)||!positive(s.chainage_m)||s.chainage_m>v.length_m+0.000001||i>0&&s.chainage_m<=v.samples[i-1].chainage_m||!['sampled_nearest','no_data','outside_dem'].includes(s.status)||(s.status==='sampled_nearest'?typeof s.elevation!=='number'||!Number.isFinite(s.elevation):s.elevation!==null))throw invalid();return {chainage_m:s.chainage_m,elevation:s.elevation,status:s.status};});
  result.dem=dem as NonNullable<AnalysisCaps['elevation_dem']>;result.unit=q.elevation_unit;result.summary='Elevation profile ready. Synthetic DEM surface samples; unknown heights stay unknown. No surveyed accuracy or bridge/tunnel road grade.';
 }
 return result;
}
const errors:Record<string,string>={ANALYSIS_BUSY:'This analysis is busy. Try again shortly.',ANALYSIS_TIMEOUT:'The analysis reached its time limit. Reduce the input and try again.',ANALYSIS_UNAVAILABLE:'The analysis worker is unavailable. Check availability.',ANALYSIS_PATH_PROOF_UNAVAILABLE:'The engine could not prove this analysis path. Try a different route.',OUT_OF_COVERAGE:'The analysis leaves supported coverage.',NO_COMPLETE_STOP_ORDER:'No complete connected stop order exists.',TRACE_MATCH_UNCERTAIN:'The trace cannot be matched continuously with enough certainty.',RELEASE_MISMATCH:'Routing data changed. Calculate directions again.',DEM_UNAVAILABLE:'The elevation source is unavailable.',TOO_COMPLEX:'The input exceeds this analysis limit.',MALFORMED_REQUEST:'Check the analysis options.'};
export async function analysisFetch(path:AnalysisKind|'analyses/capabilities',signal:AbortSignal,body?:ObjectValue):Promise<unknown>{
 const raw=body?JSON.stringify(body):undefined;if(raw&&new TextEncoder().encode(raw).length>1048576)throw Error('Analysis input exceeds the one-megabyte limit.');
 const response=await fetch(import.meta.env.BASE_URL+'api/v1/routes/'+path,{method:body?'POST':'GET',credentials:'omit',cache:'no-store',redirect:'error',signal,headers:body?{'Content-Type':'application/json'}:undefined,body:raw});
 if(!response.headers.get('Content-Type')?.toLowerCase().startsWith('application/json'))throw invalid();
 const value=JSON.parse(await boundedResponse(response,signal,2<<20));
 if(!response.ok)throw Error(errors[value?.error?.code]??'The analysis could not be completed. Check availability and try again.');
 return value;
}
