import {boundedResponse} from '../net/read-bounded';
import {BYTES,fit,members,object} from '../json-members';
export const uuid=/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/;
export type Field={type:string;label?:string;unit?:string;values?:string[];required?:boolean;nullable?:boolean};
export type Definition={schema_version:1;name:string;fields:Record<string,Field>;additional_fields?:boolean};
export type Snapshot={id:string;revision:number;etag:string;lifecycle:string;document_json:string;document_sha256:string;template_json?:string;recorded_at?:string;author?:string;reason?:string};
export type Operation={path:string;method:'POST'|'PUT';body:string;key:string;etag?:string;reason?:string;version:number;kind:'record'|'template'};
export class Failure extends Error{status:number;code:string;constructor(status:number,code:string){super(code);this.status=status;this.code=code;}}
export function setField(raw:string,key:string,value:string|undefined){const m=members(raw);if(value===undefined)m.delete(key);else{JSON.parse(value);m.set(key,value);}const text=object(m);if(!fit(text))throw Error('PAYLOAD_TOO_LARGE');return text;}
export function document(area:{id:string;revision:number;kind?:'custom_area'|'road_section'},attributes:string,template:{id:string;revision:number}|null,from:string,to:string,sources:string){
 members(attributes);const source=JSON.parse(sources);if(!Array.isArray(source)||source.some(v=>typeof v!=='string'))throw Error('Sources must be a JSON list of strings.');
 const raw=`{"schema_version":1,"subject_kind":${JSON.stringify(area.kind??'custom_area')},"subject_id":${JSON.stringify(area.id)},"subject_revision":${JSON.stringify(String(area.revision))},"attributes":${attributes},"template":${JSON.stringify(template)},"valid_from":${from?JSON.stringify(from):'null'},"valid_to":${to?JSON.stringify(to):'null'},"sources":${sources}}`;
 if(!fit(raw))throw Error('PAYLOAD_TOO_LARGE');return raw;
}
export async function request(path:string,signal:AbortSignal,op?:Operation,namespace='metadata',csrf?:string):Promise<any>{
 if(op&&(!csrf||csrf.length!==43))throw Error('Sign in again before saving.');
 const response=await fetch(new URL('api/v1/'+namespace+'/'+path,new URL(import.meta.env.BASE_URL,location.origin)),{method:op?.method??'GET',cache:'no-store',credentials:'same-origin',signal,body:op?.body,headers:op?{'X-CSRF-Token':csrf!,'Content-Type':'application/json','Idempotency-Key':op.key,...(op.etag?{'If-Match':op.etag}:{}),...(op.reason?{'X-Change-Reason':encodeURIComponent(op.reason)}:{})}:{}});
 if([401,403,404].includes(response.status)){void response.body?.cancel().catch(()=>{});throw new Failure(response.status,'Metadata access is unavailable.');}
 const raw=await boundedResponse(response,signal,5*BYTES);let value;try{value=JSON.parse(raw);}catch{throw new Failure(response.status,'Metadata is unavailable.');}if(!response.ok)throw new Failure(response.status,typeof value?.code==='string'?value.code:'METADATA_UNAVAILABLE');return value;
}
export async function snapshot(v:any):Promise<Snapshot>{
 if(!uuid.test(v?.id)||!Number.isSafeInteger(v.revision)||v.revision<1||v.etag!==`"metadata:${v.id}:${v.revision}"`||!['draft','published','withdrawn'].includes(v.lifecycle)||typeof v.document_json!=='string'||!fit(v.document_json))throw Error('Invalid metadata snapshot.');
 const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(v.document_json))),n=>n.toString(16).padStart(2,'0')).join('');if(hash!==v.document_sha256)throw Error('Metadata identity mismatch.');members(v.document_json);return v;
}
export function page(v:any):{items:{id:string;revision:number;lifecycle?:string}[];next_after?:string}{
 if(!Array.isArray(v?.items)||v.items.length>20||v.items.some((x:any)=>!uuid.test(x.id)||!Number.isSafeInteger(x.revision)||x.revision<1)||new Set(v.items.map((x:any)=>x.id)).size!==v.items.length||v.next_after!==undefined&&!uuid.test(v.next_after))throw Error('Invalid metadata page.');return v;
}
