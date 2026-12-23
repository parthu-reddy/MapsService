import type {ReleaseClient} from './release';
import {coordinate,publicFeatureID} from './model';
export type SearchRelease={release_id:string;index_release:string;source_id:string;source_sha256:string;prepared_sha256:string;coverage_release_id:string;source_effective_at:string|null;production_admitted:false};
export type PlaceDetails=Partial<Record<'opening_hours'|'phone'|'website'|'wheelchair'|'cuisine'|'brand'|'operator',string>>;
export type SearchFeature={id:string;osm_type:string;osm_id:string;name:string|null;label:{text:string;language:string|null;basis:string};category:string|null;address:Record<string,string>;geometry:{type:string;coordinates:unknown}|null;geometry_status:string;supported_coverage:boolean;details?:PlaceDetails};
export type SearchPage={release:SearchRelease;features:SearchFeature[];next_cursor:string|null;exhaustive:false;interpretation:{confidence:'unassessed';address_verified:false;ambiguity:'not_resolved';coverage_rule:'full_canonical_geometry'}};
/** `release` is absent where the point came from no search result, such as a dropped pin. */
export type Endpoint={label:string;id:string;release?:string;point:[number,number]};
/** A place another panel asks the search to open. `sequence` tells a repeated request from the last one. */
export type PlaceRequest={id:string;release:string;index:string;sequence:number};
export type EndpointChoice={endpoint:Endpoint;destination:boolean;sequence:number};
const uuid=(s:unknown)=>typeof s==='string'&&/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(s);
const hash=(s:unknown)=>typeof s==='string'&&/^sha256:[a-f0-9]{64}$/.test(s);
const digest=(s:unknown)=>typeof s==='string'&&/^[a-f0-9]{64}$/.test(s);
const invalid=()=>Error('Search data is inconsistent or changed. Submit again.');
// The source parser accepts a 256-byte tag key and 4096-byte value; category
// concatenates those with one colon. Keep the complete source value bounded.
const SOURCE_CATEGORY_LIMIT=256+1+4096;
// The same rules the server applies (internal/nationalrelease/geocoder.go), checked again here.
const phoneNumber=/^\+?\(?[0-9](?:[ .()-]*[0-9])*$/;
const webAddress=/^https:\/\/[\p{L}\p{M}\p{N}_-]+(?:\.[\p{L}\p{M}\p{N}_-]+)*\.?(?::[0-9]{1,5})?(?:[/?#].*)?$/u;
const detailText=(v:unknown):v is string=>typeof v==='string'&&v!==''&&v===v.trim()&&new TextEncoder().encode(v).length<=256&&!/[\u0000-\u001f\u007f-\u009f\ud800-\udfff\ufffd]/u.test(v);
const phone=(v:string)=>{const digits=v.replace(/[^0-9]/g,'').length;return phoneNumber.test(v)&&digits>=6&&digits<=15;};
const detailRules:Record<string,(v:string)=>boolean>={opening_hours:()=>true,phone,website:v=>webAddress.test(v)&&!/[\s\\]/.test(v),wheelchair:v=>['yes','no','limited','designated'].includes(v),cuisine:()=>true,brand:()=>true,operator:()=>true};
const validDetails=(d:unknown)=>typeof d==='object'&&d!==null&&!Array.isArray(d)&&Object.entries(d).every(([k,v])=>Object.hasOwn(detailRules,k)&&detailText(v)&&detailRules[k](v));
/** A dialling link for an accepted phone number: only the plus sign and digits. */
export const telephone=(value:string)=>'tel:'+value.replace(/[^+0-9]/g,'');
/** The release every search answer carries, held to the one already on screen when there is one. */
function checkRelease(r:SearchRelease,prior?:SearchRelease){
 if(!r||!uuid(r.release_id)||!uuid(r.coverage_release_id)||!hash(r.index_release)||!digest(r.source_sha256)||!digest(r.prepared_sha256)||typeof r.source_id!=='string'||!r.source_id||r.production_admitted!==false||r.source_effective_at!==null&&typeof r.source_effective_at!=='string')throw invalid();
 if(prior&&JSON.stringify(r)!==JSON.stringify(prior))throw invalid();
}
export function checkSearchPage(p:SearchPage,prior?:SearchRelease):SearchPage{try{
 const r=p.release,i=p.interpretation;
 checkRelease(r,prior);
 if(!i||i.confidence!=='unassessed'||i.address_verified!==false||i.ambiguity!=='not_resolved'||i.coverage_rule!=='full_canonical_geometry'||p.exhaustive!==false||!Array.isArray(p.features)||p.features.length>50||p.next_cursor!==null&&(typeof p.next_cursor!=='string'||p.next_cursor.length>4096))throw invalid();
 const seen=new Set<string>();let vertices=0;
 for(const f of p.features){
  if(!f||!publicFeatureID(f.id)||typeof f.osm_id!=='string'||f.id!=='osm:'+f.osm_type+':'+f.osm_id||seen.has(f.id)||f.name!==null&&(typeof f.name!=='string'||f.name.length>16384)||f.category!==null&&(typeof f.category!=='string'||new TextEncoder().encode(f.category).length>SOURCE_CATEGORY_LIMIT)||!f.label||typeof f.label.text!=='string'||!f.label.text||f.label.text.length>4096||typeof f.supported_coverage!=='boolean'||!f.address||Array.isArray(f.address)||Object.entries(f.address).some(([k,v])=>k.length>256||typeof v!=='string'||v.length>16384)||f.details!==undefined&&!validDetails(f.details))throw invalid();seen.add(f.id);
  if(f.geometry!==null){if(!f.supported_coverage||f.geometry_status!=='available'||!['Point','LineString','Polygon','MultiPolygon'].includes(f.geometry.type))throw invalid();
   const walk=(a:unknown):void=>{if(!Array.isArray(a)||!a.length)throw invalid();if(typeof a[0]==='number'){if(a.length!==2||a.some(v=>typeof v!=='number'||!Number.isFinite(v))||Math.abs(a[0])>180||Math.abs(a[1])>90||++vertices>20000)throw invalid();}else a.forEach(walk);};walk(f.geometry.coordinates);
   if(f.geometry.type==='Point'&&(!Array.isArray(f.geometry.coordinates)||typeof f.geometry.coordinates[0]!=='number'))throw invalid();
  }else if(f.geometry_status==='available'||f.supported_coverage)throw invalid();
 }return p;
}catch{throw invalid();}}
export type Suggestion={kind:'place'|'pin_code'|'coordinate';id:string;label:string;secondary:string;category:string;point:[number,number]};
export type SuggestPage={release:SearchRelease;suggestions:Suggestion[];exhaustive:false};
const lonLat=(lon:unknown,lat:unknown)=>typeof lon==='number'&&typeof lat==='number'&&Math.abs(lon)<=180&&Math.abs(lat)<=90;
const decimal=/^-?\d+(\.\d+)?$/;
function suggestionID(kind:string,id:string){
 if(kind==='place')return publicFeatureID(id);
 if(kind==='pin_code')return /^pin:\d{6}$/.test(id);
 if(kind!=='coordinate'||!id.startsWith('lonlat:'))return false;
 const parts=id.slice(7).split(',');
 return parts.length===2&&parts.every(v=>decimal.test(v))&&lonLat(Number(parts[0]),Number(parts[1]));
}
export function checkSuggestPage(p:SuggestPage,prior?:SearchRelease):SuggestPage{try{
 checkRelease(p.release,prior);
 if(p.exhaustive!==false||!Array.isArray(p.suggestions)||p.suggestions.length>10)throw invalid();
 const seen=new Set<string>();
 for(const s of p.suggestions){
  if(!s||typeof s.id!=='string'||!suggestionID(s.kind,s.id)||seen.has(s.id)||typeof s.label!=='string'||!s.label||s.label.length>4096||typeof s.secondary!=='string'||s.secondary.length>4096||typeof s.category!=='string'||s.category.length>SOURCE_CATEGORY_LIMIT||!Array.isArray(s.point)||s.point.length!==2||!lonLat(s.point[0],s.point[1]))throw invalid();
  seen.add(s.id);
 }return p;
}catch{throw invalid();}}
export function featureEndpoint(f:SearchFeature,r:SearchRelease):Endpoint|null{
 if(f.geometry?.type!=='Point'||!f.supported_coverage)return null;
 const p=f.geometry.coordinates as [number,number];return {label:f.label.text,id:f.id,release:r.release_id+' / '+r.index_release,point:[...p]};
}
export function sameFeature(a:SearchFeature,b:SearchFeature){return a.id===b.id&&JSON.stringify(a.geometry)===JSON.stringify(b.geometry)&&a.label.text===b.label.text&&JSON.stringify(a.address)===JSON.stringify(b.address);}
export function checkCountryPostcodeObservation(v:any,code:string,enabled:boolean):string{
 if(!enabled||!/^\d{6}$/.test(code)||v?.kind!=='postcode_observation'||v.country_iso!=='IN'||v.postal_code!==code||v.observation_status!=='observed'||v.official_directory!==false||v.boundary_available!==false||v.coverage_complete!==false)throw invalid();
 checkSearchPage({release:v.release,features:[],next_cursor:null,exhaustive:false,interpretation:{confidence:'unassessed',address_verified:false,ambiguity:'not_resolved',coverage_rule:'full_canonical_geometry'}});
 return code;
}
export function coordinateEndpoint(raw:string,v:any,allowCountry=false):Endpoint{
 const text=raw.trim(),order=text.startsWith('lonlat:')?'lonlat':text.startsWith('latlon:')?'latlon':null;
 const parts=text.slice(7).split(',');if(!order||parts.length!==2)throw invalid();
 const expected=coordinate(...(order==='lonlat'?parts:parts.reverse()) as [string,string]);
 if(v?.kind!=='coordinate'||v.location?.lon!==expected[0]||v.location?.lat!==expected[1]||!v.postal||!Array.isArray(v.postal.matches)||v.postal.release?.country_iso!=='IN'||!uuid(v.postal.release?.release_id)||!uuid(v.postal.release?.coverage_release_id))throw invalid();
 if(allowCountry&&v.coordinate_scope==='country_development'){
  if(expected[0]<67||expected[0]>99||expected[1]<5||expected[1]>38)throw invalid();
  const page=checkSearchPage({release:v.coordinate_release,features:[],next_cursor:null,exhaustive:false,interpretation:{confidence:'unassessed',address_verified:false,ambiguity:'not_resolved',coverage_rule:'full_canonical_geometry'}});
  return {label:'Chosen coordinate; postal coverage may be unavailable',id:'coordinate',release:'Search '+page.release.release_id+' / '+page.release.index_release,point:expected};
 }
 if(v.postal.supported_coverage!==true)throw Error('Coordinate is outside supported coverage.');
 return {label:'Chosen coordinate',id:'coordinate',release:'Postal '+v.postal.release.release_id+' / coverage '+v.postal.release.coverage_release_id,point:expected};
}
export function searchText(s:string){if(!s.trim()||new TextEncoder().encode(s).length>128||/[\u0000-\u001f\u007f]/.test(s))throw Error('Enter up to 128 UTF-8 bytes of search text.');return s;}
const messages:Record<string,string>={SEARCH_UNAVAILABLE:'Local search is unavailable. Try again; coordinate and PIN search may still work.',POSTAL_UNAVAILABLE:'Postal data is unavailable. Try again.',SEARCH_BUSY:'Search is busy. Try again.',PRIVATE_SEARCH_UNAVAILABLE:'Private content search is not connected yet.',OUT_OF_COVERAGE:'This location is outside supported coverage.',UNKNOWN_POSTAL_CODE:'This PIN is unknown in the selected directory.',AMBIGUOUS_COORDINATES:'Use lonlat:longitude,latitude or latlon:latitude,longitude.',FEATURE_NOT_FOUND:'This source feature is no longer available. Submit again.',FEATURE_UNAVAILABLE:'This source feature is unavailable in this search index. Select another feature.',STALE_SEARCH_CONTEXT:'The search release changed. Submit again.',SOURCE_CONTEXT_MISMATCH:'The search source changed. Submit again.',TOO_COMPLEX:'The query exceeds search limits. Use a smaller query or area.'};
export async function discoveryRequest<T>(path:string,params:URLSearchParams,signal:AbortSignal,release?:ReleaseClient):Promise<T>{
 const started=performance.now(),deadline=AbortSignal.any([signal,AbortSignal.timeout(10000)]);
 let response:Response|undefined,stage='request',serviceMessage:string|undefined;
 const diagnostic=(cause:string)=>console.info(JSON.stringify({operation:'public_search',stage,cause,elapsed_ms:Math.max(0,Math.round(performance.now()-started)),request_id:response?.headers.get('X-Request-ID')?.match(/^[a-zA-Z0-9-]{1,80}$/)?.[0]??null}));
 let reader:ReadableStreamDefaultReader<Uint8Array>|undefined,complete=false;
 const abort=()=>{void reader?.cancel().catch(()=>{});};
 try{
  if(!['search','reverse','pois','suggest'].includes(path)&&!(path.startsWith('features/')&&publicFeatureID(path.slice(9))))throw invalid();
  deadline.throwIfAborted();
  response=release?await release.fetch('search',path+(params.size?'?'+params:''),deadline):await fetch(import.meta.env.BASE_URL+'api/v1/'+path+(params.size?'?'+params:''),{signal:deadline,credentials:'omit',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer',headers:{Accept:'application/json'}});
  stage='response';
  reader=response.body?.getReader();if(!reader)throw invalid();
  deadline.addEventListener('abort',abort,{once:true});deadline.throwIfAborted();
  // Bound the stream before decoding; neither Content-Length nor EOF is trusted.
  const chunks:Uint8Array[]=[];let bytes=0;
  for(;;){const {value,done}=await reader.read();deadline.throwIfAborted();if(done){complete=true;break;}bytes+=value.length;if(bytes>1048576)throw invalid();chunks.push(value);}
  const data=new Uint8Array(bytes);let offset=0;for(const b of chunks){data.set(b,offset);offset+=b.length;}
  stage='decode';
  let v;try{v=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(data));}catch{throw invalid();}
  if(!response.ok){serviceMessage=messages[v?.error?.code]??'Search could not be completed. Try again.';diagnostic('service_rejected');throw Error(serviceMessage);}
  return v as T;
 }catch(error){
  if(deadline.aborted){diagnostic(signal.aborted?'request_cancelled':'request_timeout');if(signal.aborted)throw new DOMException('Search cancelled','AbortError');throw Error('Local search timed out. Try again.');}
  if(stage==='request'){diagnostic('request_unavailable');throw Error('Local search is unavailable. Try again.');}
  if(!serviceMessage)diagnostic('response_invalid');
  throw serviceMessage?Error(serviceMessage):invalid();
 }finally{
  deadline.removeEventListener('abort',abort);
  if(reader){try{if(!complete)await reader.cancel().catch(()=>{});}finally{reader.releaseLock();}}
 }
}

export function manualPoint(lon:string,lat:string){return coordinate(lon,lat);}
