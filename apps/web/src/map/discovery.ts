import type {ReleaseClient} from './release';
import {coordinate} from './model';
export type SearchRelease={release_id:string;index_release:string;source_id:string;source_sha256:string;prepared_sha256:string;coverage_release_id:string;source_effective_at:string|null;production_admitted:false};
export type SearchFeature={id:string;osm_type:string;osm_id:string;name:string|null;label:{text:string;language:string|null;basis:string};category:string|null;address:Record<string,string>;geometry:{type:string;coordinates:unknown}|null;geometry_status:string;supported_coverage:boolean};
export type SearchPage={release:SearchRelease;features:SearchFeature[];next_cursor:string|null;exhaustive:false;interpretation:{confidence:'unassessed';address_verified:false;ambiguity:'not_resolved';coverage_rule:'full_canonical_geometry'}};
export type Endpoint={label:string;id:string;release:string;point:[number,number]};
export type EndpointChoice={endpoint:Endpoint;destination:boolean;sequence:number};
const uuid=(s:unknown)=>typeof s==='string'&&/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(s);
const hash=(s:unknown)=>typeof s==='string'&&/^sha256:[a-f0-9]{64}$/.test(s);
const digest=(s:unknown)=>typeof s==='string'&&/^[a-f0-9]{64}$/.test(s);
const invalid=()=>Error('Search data is inconsistent or changed. Submit again.');
export function checkSearchPage(p:SearchPage,prior?:SearchRelease):SearchPage{try{
 const r=p.release,i=p.interpretation;
 if(!r||!uuid(r.release_id)||!uuid(r.coverage_release_id)||!hash(r.index_release)||!digest(r.source_sha256)||!digest(r.prepared_sha256)||typeof r.source_id!=='string'||!r.source_id||r.production_admitted!==false||r.source_effective_at!==null&&typeof r.source_effective_at!=='string'||!i||i.confidence!=='unassessed'||i.address_verified!==false||i.ambiguity!=='not_resolved'||i.coverage_rule!=='full_canonical_geometry'||p.exhaustive!==false||!Array.isArray(p.features)||p.features.length>50||p.next_cursor!==null&&(typeof p.next_cursor!=='string'||p.next_cursor.length>4096))throw invalid();
 if(prior&&JSON.stringify(r)!==JSON.stringify(prior))throw invalid();
 const seen=new Set<string>();let vertices=0;
 for(const f of p.features){
  if(!f||!['node','way','relation'].includes(f.osm_type)||!/^[1-9][0-9]{0,19}$/.test(f.osm_id)||f.id!=='osm:'+f.osm_type+':'+f.osm_id||seen.has(f.id)||!f.label||typeof f.label.text!=='string'||!f.label.text||f.label.text.length>4096||typeof f.supported_coverage!=='boolean'||!f.address||Object.entries(f.address).some(([k,v])=>k.length>256||typeof v!=='string'||v.length>16384))throw invalid();seen.add(f.id);
  if(f.geometry!==null){if(!f.supported_coverage||f.geometry_status!=='available'||!['Point','LineString','Polygon','MultiPolygon'].includes(f.geometry.type))throw invalid();
   const walk=(a:unknown):void=>{if(!Array.isArray(a)||!a.length)throw invalid();if(typeof a[0]==='number'){if(a.length!==2||a.some(v=>typeof v!=='number'||!Number.isFinite(v))||Math.abs(a[0])>180||Math.abs(a[1])>90||++vertices>20000)throw invalid();}else a.forEach(walk);};walk(f.geometry.coordinates);
   if(f.geometry.type==='Point'&&(!Array.isArray(f.geometry.coordinates)||typeof f.geometry.coordinates[0]!=='number'))throw invalid();
  }else if(f.geometry_status==='available'||f.supported_coverage)throw invalid();
 }return p;
}catch{throw invalid();}}
export function featureEndpoint(f:SearchFeature,r:SearchRelease):Endpoint|null{
 if(f.geometry?.type!=='Point'||!f.supported_coverage)return null;
 const p=f.geometry.coordinates as [number,number];return {label:f.label.text,id:f.id,release:r.release_id+' / '+r.index_release,point:[...p]};
}
export function sameFeature(a:SearchFeature,b:SearchFeature){return a.id===b.id&&JSON.stringify(a.geometry)===JSON.stringify(b.geometry)&&a.label.text===b.label.text&&JSON.stringify(a.address)===JSON.stringify(b.address);}
export function coordinateEndpoint(raw:string,v:any):Endpoint{
 const text=raw.trim(),order=text.startsWith('lonlat:')?'lonlat':text.startsWith('latlon:')?'latlon':null;
 const parts=text.slice(7).split(',');if(!order||parts.length!==2)throw invalid();
 const expected=coordinate(...(order==='lonlat'?parts:parts.reverse()) as [string,string]);
 if(v?.kind!=='coordinate'||v.location?.lon!==expected[0]||v.location?.lat!==expected[1]||!v.postal||!Array.isArray(v.postal.matches)||v.postal.release?.country_iso!=='IN'||!uuid(v.postal.release?.release_id)||!uuid(v.postal.release?.coverage_release_id))throw invalid();
 if(v.postal.supported_coverage!==true)throw Error('Coordinate is outside supported coverage.');
 return {label:'Chosen coordinate',id:'coordinate',release:'Postal '+v.postal.release.release_id+' / coverage '+v.postal.release.coverage_release_id,point:expected};
}
export function searchText(s:string){if(!s.trim()||new TextEncoder().encode(s).length>128||/[\u0000-\u001f\u007f]/.test(s))throw Error('Enter up to 128 UTF-8 bytes of search text.');return s;}
const messages:Record<string,string>={SEARCH_UNAVAILABLE:'Local search is unavailable. Try again; coordinate and PIN search may still work.',SEARCH_BUSY:'Search is busy. Try again.',PRIVATE_SEARCH_UNAVAILABLE:'Private content search is not connected yet.',OUT_OF_COVERAGE:'This location is outside supported coverage.',UNKNOWN_POSTAL_CODE:'This PIN is unknown in the selected directory.',AMBIGUOUS_COORDINATES:'Use lonlat:longitude,latitude or latlon:latitude,longitude.',FEATURE_NOT_FOUND:'This source feature is no longer available. Submit again.',STALE_SEARCH_CONTEXT:'The search release changed. Submit again.',SOURCE_CONTEXT_MISMATCH:'The search source changed. Submit again.',TOO_COMPLEX:'The query exceeds search limits. Use a smaller query or area.'};
export async function discoveryRequest<T>(path:string,params:URLSearchParams,signal:AbortSignal,release?:ReleaseClient):Promise<T>{
 const response=release?await release.fetch('search',path+(params.size?'?'+params:''),signal):await fetch(import.meta.env.BASE_URL+'api/v1/'+path+(params.size?'?'+params:''),{signal,credentials:'omit',cache:'no-store',referrerPolicy:'no-referrer',headers:{Accept:'application/json'}});
 // Bound the stream before decoding; Content-Length is optional/untrusted.
 const reader=response.body?.getReader();if(!reader)throw invalid();const chunks:Uint8Array[]=[];let bytes=0;
 try{for(;;){const {value,done}=await reader.read();if(done)break;bytes+=value.length;if(bytes>1048576)throw Error('Search response exceeds the display budget.');chunks.push(value);}}catch(e){await reader.cancel();throw e;}
 const data=new Uint8Array(bytes);let offset=0;for(const b of chunks){data.set(b,offset);offset+=b.length;}const v=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(data));
 if(!response.ok)throw Error(messages[v?.error?.code]??'Search could not be completed. Try again.');return v as T;
}
export function manualPoint(lon:string,lat:string){return coordinate(lon,lat);}
