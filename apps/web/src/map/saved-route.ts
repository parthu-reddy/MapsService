import {members,fit,object} from '../metadata/client';
import {boundedResponse} from '../areas/response';
import {checkDirections,type Direction,type DirectionSet,type Mode} from './directions';
export const routeID=/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
export type PathPosition={leg:number;segment:number;fraction_ppm:number};
export type NoteScope={kind:'whole_route'|'point'|'segment';start?:PathPosition;end?:PathPosition};
export type PathNote={id:string;revision:number;path_revision:number;scope:NoteScope;anchors:number[][];record_json:string};
export type SavedRoute={annotations:PathNote[];id:string;revision:number;name:string;state:'active'|'archived';path_revision:number;path_json:string;path_sha256:string;direction:Direction;roadInspection:boolean};
export async function savedRoute(value:any,id:string,expectedRevision=0):Promise<SavedRoute>{
 if(!routeID.test(id)||expectedRevision!==0&&value?.revision!==expectedRevision||value?.id!==id||!Number.isSafeInteger(value.revision)||value.revision<1||!Number.isSafeInteger(value.path_revision)||value.path_revision<1||value.path_revision>value.revision||!['active','archived'].includes(value.state)||typeof value.name!=='string'||!value.name.trim()||new TextEncoder().encode(value.name).length>256||typeof value.path_json!=='string'||new TextEncoder().encode(value.path_json).length>524288||! /^[a-f0-9]{64}$/.test(value.path_sha256))throw Error('Invalid saved route.');
 const bytes=new TextEncoder().encode(value.path_json),hash=[...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(n=>n.toString(16).padStart(2,'0')).join('');
 if(hash!==value.path_sha256)throw Error('Saved path identity changed.');
 const p=JSON.parse(value.path_json),d=p.direction,c=p.selection;
 if(p.schema_version!==1||!c||!p.options||!d||!['car','truck','bicycle','pedestrian'].includes(p.options.profile)||!Number.isInteger(c.selected_alternative)||c.selected_alternative<0||c.selected_alternative>2)throw Error('Invalid saved path context.');
 checkDirections({id:c.set_id,routes:[d],coverage_snapshot:c.coverage_snapshot,coverage_source_release_id:c.coverage_source_release_id,profile_gate:c.profile_gate,alternatives_supported:d.requested_locations.length===2},{locations:d.requested_locations,profile:p.options.profile as Mode,graph_release:d.graph_release,coverage_snapshot:c.coverage_snapshot,profile_gate:c.profile_gate,exclude_ferries:!!p.options.exclude_ferries});
 const notes=value.annotations;
 if(!Array.isArray(notes)||notes.length>100||new Set(notes.map((a:PathNote)=>a.id)).size!==notes.length)throw Error('Invalid saved annotations.');
 for(const a of notes){
  if(!routeID.test(a?.id)||!Number.isSafeInteger(a.revision)||a.revision<1||a.path_revision!==value.path_revision||typeof a.record_json!=='string'||!fit(a.record_json))throw Error('Invalid saved annotation.');
  const fields=members(a.record_json),record=JSON.parse(a.record_json);members(fields.get('attributes')??'');
  if(record.schema_version!==1||record.subject_kind!=='saved_route'||record.subject_id!==id||record.subject_revision!==String(value.path_revision))throw Error('Annotation path changed.');
  const anchors=scopeAnchors(d,a.scope);if(JSON.stringify(anchors)!==JSON.stringify(a.anchors))throw Error('Annotation anchor changed.');
 }
 const binding=p.road_binding;
 const roadInspection=binding!==undefined;
 if(roadInspection&&(!binding||! /^[a-f0-9]{64}$/.test(binding.catalog_sha256)||
     !Array.isArray(binding.spans)||binding.spans.length<1||binding.spans.length>128))throw Error('Invalid road binding.');
 return {...value,direction:d,roadInspection};
}
export async function loadSavedRoute(id:string,signal:AbortSignal,revision=0){
 if(!routeID.test(id)||!Number.isSafeInteger(revision)||revision<0)throw Error('Enter a saved route reference.');
 const response=await fetch(import.meta.env.BASE_URL+'api/v1/saved-routes/'+id+(revision?'/revisions/'+revision:''),{signal,credentials:'same-origin',cache:'no-store',referrerPolicy:'no-referrer',headers:{Accept:'application/json'}});
 const raw=await boundedResponse(response,signal,16<<20);
 if(!response.ok)throw Error('Saved route unavailable or access changed.');
 return savedRoute(JSON.parse(raw),id,revision);
}

export function selectedReference(set:DirectionSet,alternative:number){
 if(!/^[a-f0-9]{64}$/.test(set.save_selection??'')||!Number.isInteger(alternative)||alternative<0||alternative>=set.routes.length)throw Error('This calculation is unavailable for saving. Calculate again.');
 return {token:set.save_selection!,set_id:set.id,direction_id:set.routes[alternative].id,selected_alternative:alternative,computed_at_utc:set.routes[alternative].computed_at_utc};
}
export function scopeAnchors(d:Direction,s:NoteScope):number[][]{
 const offset=(p:PathPosition)=>d.legs.slice(0,p.leg).reduce((n,l)=>n+l.coordinates.length-1,0)*1000000+p.segment*1000000+p.fraction_ppm;
 const anchor=(p:PathPosition|undefined)=>{if(!p||![p.leg,p.segment,p.fraction_ppm].every(Number.isSafeInteger)||p.leg<0||p.leg>=d.legs.length)throw Error('Choose a position on the saved path.');const g=d.legs[p.leg].coordinates;if(p.segment<0||p.segment>=g.length-1||p.fraction_ppm<0||p.fraction_ppm>1000000||p.fraction_ppm===1000000&&p.segment!==g.length-2)throw Error('Choose a valid saved path segment and fraction.');const a=g[p.segment],b=g[p.segment+1];if(a[0]===b[0]&&a[1]===b[1])throw Error('Choose a nonzero path segment.');const fraction=p.fraction_ppm/1000000;return a.map((v,i)=>v+(b[i]-v)*fraction);};
 if(s?.kind==='whole_route'&&!s.start&&!s.end)return [];
 if(!s||!['point','segment'].includes(s.kind))throw Error('Choose an annotation scope.');
 const a=anchor(s.start);if(s.kind==='point'&&!s.end)return [a];
 if(s.kind!=='segment'||!s.end)throw Error('Choose a path interval.');const b=anchor(s.end);if(offset(s.end)<=offset(s.start!))throw Error('The annotation interval must have positive path extent.');return [a,b];
}
export function noteFields(note:PathNote){return members(note.record_json).get('attributes')!;}
export function replaceSavedRoute(value:SavedRoute,set:DirectionSet,alternative:number):RouteMutation{
 return {path:'/'+value.id+'/path',key:crypto.randomUUID(),etag:`"saved-route:${value.id}:${value.revision}"`,body:JSON.stringify({selection:selectedReference(set,alternative)})};
}
export function putPathNote(value:SavedRoute,id:string,scope:NoteScope,attributes:string):RouteMutation{
 if(id&&!routeID.test(id))throw Error('Invalid annotation reference.');members(attributes);scopeAnchors(value.direction,scope);
 let record=`{"schema_version":1,"subject_kind":"saved_route","subject_id":${JSON.stringify(value.id)},"subject_revision":${JSON.stringify(String(value.path_revision))},"attributes":${attributes}}`;
 const previous=value.annotations.find(a=>a.id===id);if(previous){const fields=members(previous.record_json);fields.set('attributes',attributes);record=object(fields);}
 if(!fit(record))throw Error('Annotation exceeds 65,536 bytes.');
 return {path:'/'+value.id+'/annotations',key:crypto.randomUUID(),etag:`"saved-route:${value.id}:${value.revision}"`,body:JSON.stringify({id,path_revision:value.path_revision,scope,record_json:record})};
}
export function removePathNote(value:SavedRoute,id:string):RouteMutation{
 if(!value.annotations.some(a=>a.id===id))throw Error('Choose an annotation on this path.');return {path:'/'+value.id+'/annotations/'+id+'/remove',key:crypto.randomUUID(),etag:`"saved-route:${value.id}:${value.revision}"`,body:'{}'};
}
export class SavedRouteFailure extends Error{readonly status:number;constructor(status:number,message:string){super(message);this.status=status;this.name='SavedRouteFailure';}}
export type RouteMutation={path:string;key:string;body:string;etag?:string};
export function changeRouteArchive(value:SavedRoute):RouteMutation{
 return {path:'/'+value.id+'/'+(value.state==='active'?'archive':'restore'),key:crypto.randomUUID(),etag:`"saved-route:${value.id}:${value.revision}"`,body:'{}'};
}
export function createSavedRoute(set:DirectionSet,alternative:number,name:string):RouteMutation{
 if(!name.trim()||new TextEncoder().encode(name).length>256||name.includes('\0'))throw Error('Enter a route name of at most 256 bytes.');
 return {path:'',key:crypto.randomUUID(),body:JSON.stringify({name,selection:selectedReference(set,alternative)})};
}
export function renameSavedRoute(value:SavedRoute,name:string):RouteMutation{
 if(!name.trim()||new TextEncoder().encode(name).length>256||name.includes('\0'))throw Error('Enter a route name of at most 256 bytes.');
 return {path:'/'+value.id+'/name',key:crypto.randomUUID(),etag:`"saved-route:${value.id}:${value.revision}"`,body:JSON.stringify({name})};
}
export async function mutateSavedRoute(op:RouteMutation,signal:AbortSignal,csrf:string):Promise<string>{
 if(csrf.length!==43)throw Error('Sign in again before saving.');
 const response=await fetch(import.meta.env.BASE_URL+'api/v1/saved-routes'+op.path,{method:'POST',signal,credentials:'same-origin',cache:'no-store',referrerPolicy:'no-referrer',headers:{Accept:'application/json','Content-Type':'application/json','X-CSRF-Token':csrf,'Idempotency-Key':op.key,...(op.etag?{'If-Match':op.etag}:{})},body:op.body});
 // Authority denial is meaningful even when an intermediary returns an invalid
 // or oversized error body. Do not delay private cleanup by parsing that body.
 if([401,403,404].includes(response.status)){void response.body?.cancel().catch(()=>{});throw new SavedRouteFailure(response.status,'Saved route unavailable or access changed.');}
 const raw=await boundedResponse(response,signal,4096);let value;try{value=JSON.parse(raw);}catch{if(response.ok)throw Error('Save reply unavailable. Retry the same save.');}
 if(!response.ok){const code=value?.error?.code;throw new SavedRouteFailure(response.status,code==='SAVED_SELECTION_EXPIRED'?'The calculation expired. A committed save can still be retried; otherwise calculate again.':code==='STALE_REVISION'||code==='PATH_REVISION_MISMATCH'?'The saved route changed. Reload before editing.':code==='INVALID_SAVED_ROUTE'||code==='MALFORMED_REQUEST'||code==='TOO_COMPLEX'||code==='SAVED_ROUTE_TOO_COMPLEX'||code==='PAYLOAD_TOO_LARGE'?'The annotation or edit was refused. Load the current route before changing it.':response.status===404?'Saved route unavailable or access changed.':'Save reply unavailable. Retry the same save.');}
 const expectedID=op.path.split('/')[1];
 if(!value||expectedID&&value.resource_id!==expectedID||!routeID.test(value.resource_id)||!routeID.test(value.event_id)||!Number.isSafeInteger(value.revision)||value.revision<1)throw Error('Invalid save reply. Retry the same save.');
 return value.resource_id;
}
