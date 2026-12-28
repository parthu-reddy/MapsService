import {boundedResponse} from '../net/read-bounded';
import {checkResult,IMPORT_BYTES,type Result} from './model';
export type RepairProvenance={revision:number;input_sha256:string;preview_sha256:string;algorithm:'postgis_makevalid_v1';reason:string};
export type RepairConsent={before:string;after:string;preview:string};
export type SavedArea=Result&{publication?:'draft'|'published';repair?:RepairProvenance;id:string;revision:number;lifecycle:'active'|'archived';etag:string;document_json:string;document_sha256:string;committed_revision?:number;operation_key?:string};
export type SavedPage={items:{id:string;revision:number;label?:string;label_truncated?:boolean}[];next_after?:string};
export type SaveOperation={method:'POST'|'PUT';path:string;key:string;etag?:string;body:string;version:number;repairMatch?:string};
const uuid=/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/;
export class AreaFailure extends Error{status:number;code:string;constructor(status:number,code:string){super(code);this.status=status;this.code=code;}}
export async function areaRequest(path:string,signal:AbortSignal,operation?:SaveOperation,csrf?:string):Promise<any>{
 if(operation&&(!csrf||csrf.length!==43))throw Error('Sign in again before saving.');
 const response=await fetch(new URL('api/v1/areas'+path,new URL(import.meta.env.BASE_URL,location.origin)),{method:operation?.method??'GET',credentials:path.split('?')[0].endsWith('/publication')?'omit':'same-origin',cache:'no-store',signal,headers:operation?{'X-CSRF-Token':csrf!,'Content-Type':'application/json','Idempotency-Key':operation.key,...(operation.etag?{'If-Match':operation.etag}:{}),...(operation.repairMatch?{'If-Repair-Match':`"area-repair:${operation.repairMatch}"`}:{})}:{},body:operation?.body});
 if([401,403,404].includes(response.status)){void response.body?.cancel().catch(()=>{});throw new AreaFailure(response.status,'Area access is unavailable.');}
 const text=await boundedResponse(response,signal,IMPORT_BYTES*2);
 let value;try{value=JSON.parse(text);}catch{throw new AreaFailure(response.status,'Area saving is unavailable. Draft retained.');}
 if(!response.ok)throw new AreaFailure(response.status,typeof value.code==='string'?value.code:typeof value.error?.code==='string'?value.error.code:'AREA_UNAVAILABLE');
 return value;
}
// Export the committed snapshot, preserving its exact canonical number tokens.
// Unsaved edits never become a server-authorized saved-resource download.
export async function savedAreaExport(area:SavedArea,signal:AbortSignal):Promise<string>{
 if(!uuid.test(area.id)||!Number.isSafeInteger(area.revision)||area.revision<1||area.etag!==`"area:${area.id}:${area.revision}"`)throw Error('Load a saved area before exporting.');
 const response=await fetch(new URL('api/v1/areas/'+area.id+'/export',new URL(import.meta.env.BASE_URL,location.origin)),{credentials:'same-origin',cache:'no-store',signal});
 if(!response.ok){void response.body?.cancel().catch(()=>{});throw new AreaFailure(response.status,'Saved area export is unavailable.');}
 const cache=(response.headers.get('Cache-Control')??'').toLowerCase().split(',').map(v=>v.trim());
 if(response.headers.get('ETag')!==area.etag||!cache.includes('private')||!cache.includes('no-store')||cache.includes('public')||response.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase()!=='application/json'||response.headers.get('Content-Disposition')!==`attachment; filename="area-${area.id}.json"`){void response.body?.cancel().catch(()=>{});throw Error('Saved area export identity is unavailable. Load the current revision again.');}
 const raw=await boundedResponse(response,signal,IMPORT_BYTES+256);
 if(raw!==`{"format":"maps-area-v1","crs":"EPSG:4326","document":${area.document_json}}`)throw Error('Saved area export differs from the loaded revision. Load it again.');
 return raw;
}
export async function savedSnapshot(value:any):Promise<SavedArea>{
 if(!uuid.test(value?.id)||!Number.isSafeInteger(value.revision)||value.revision<1||!['active','archived'].includes(value.lifecycle)||value.etag!==`"area:${value.id}:${value.revision}"`||typeof value.document_json!=='string'||!/^[a-f0-9]{64}$/.test(value.document_sha256))throw Error('Invalid saved area response. Draft retained.');
 if(value.publication!==undefined&&!['draft','published'].includes(value.publication))throw Error('Invalid saved publication state. Draft retained.');
 const bytes=new TextEncoder().encode(value.document_json),digest=await crypto.subtle.digest('SHA-256',bytes),hash=Array.from(new Uint8Array(digest),b=>b.toString(16).padStart(2,'0')).join('');
 if(hash!==value.document_sha256)throw Error('Saved document identity mismatch. Draft retained.');
 if(value.repair!==undefined){const p=value.repair;if(!p||p.revision!==value.revision||p.algorithm!=='postgis_makevalid_v1'||p.reason!=='Topology repair accepted from the displayed preview.'||!['input_sha256','preview_sha256'].every(k=>/^[a-f0-9]{64}$/.test(p[k]))||Object.keys(p).sort().join(',')!=='algorithm,input_sha256,preview_sha256,reason,revision')throw Error('Invalid saved repair provenance. Draft retained.');}
 const document=JSON.parse(value.document_json),result=checkResult('validate',{...value,document,geometry:document.geometry});
 if(value.committed_revision!==undefined&&(!Number.isSafeInteger(value.committed_revision)||value.committed_revision<1||value.committed_revision>value.revision))throw Error('Invalid save acknowledgement. Draft retained.');
 return {...value,...result};
}
export function savedPage(value:any):SavedPage{
 if(!Array.isArray(value?.items)||value.items.length>20||value.items.some((v:any)=>!uuid.test(v.id)||!Number.isSafeInteger(v.revision)||v.revision<1)||new Set(value.items.map((v:any)=>v.id)).size!==value.items.length||(value.next_after!==undefined&&!uuid.test(value.next_after)))throw Error('Invalid saved area list.');
 return value;
}

export async function publicSnapshot(value:any,id:string,revision:number):Promise<{area:SavedArea;metadata:{items:{id:string;document_json:string}[]}}> {
 const area=await savedSnapshot(value?.area);
 if(area.id!==id||area.revision!==revision||area.lifecycle!=='active'||area.publication!=='published'||!Number.isSafeInteger(value.content_revision)||value.content_revision<1||value.content_revision>=revision||!Array.isArray(value.metadata?.items)||value.metadata.items.length>20||value.metadata.items.some((item:any)=>!uuid.test(item.id)||typeof item.document_json!=='string'))throw Error('Invalid public area response.');
 return value;
}
