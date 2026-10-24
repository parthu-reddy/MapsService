import {boundedResponse} from './response';
import {checkResult,IMPORT_BYTES,type Result} from './model';
export type SavedArea=Result&{id:string;revision:number;lifecycle:'active'|'archived';etag:string;document_json:string;document_sha256:string;committed_revision?:number;operation_key?:string};
export type SavedPage={items:{id:string;revision:number}[];next_after?:string};
export type SaveOperation={method:'POST'|'PUT';path:string;key:string;etag?:string;body:string;version:number};
const uuid=/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/;
export class AreaFailure extends Error{status:number;code:string;constructor(status:number,code:string){super(code);this.status=status;this.code=code;}}
export async function areaRequest(path:string,signal:AbortSignal,operation?:SaveOperation):Promise<any>{
 const response=await fetch(new URL('api/v1/areas'+path,new URL(import.meta.env.BASE_URL,location.origin)),{method:operation?.method??'GET',credentials:'same-origin',cache:'no-store',signal,headers:operation?{'Content-Type':'application/json','Idempotency-Key':operation.key,...(operation.etag?{'If-Match':operation.etag}:{})}:{},body:operation?.body});
 const text=await boundedResponse(response,signal,IMPORT_BYTES*2);
 let value;try{value=JSON.parse(text);}catch{throw new AreaFailure(response.status,'Area saving is unavailable. Draft retained.');}
 if(!response.ok)throw new AreaFailure(response.status,typeof value.code==='string'?value.code:'AREA_UNAVAILABLE');
 return value;
}
export async function savedSnapshot(value:any):Promise<SavedArea>{
 if(!uuid.test(value?.id)||!Number.isSafeInteger(value.revision)||value.revision<1||!['active','archived'].includes(value.lifecycle)||value.etag!==`"area:${value.id}:${value.revision}"`||typeof value.document_json!=='string'||!/^[a-f0-9]{64}$/.test(value.document_sha256))throw Error('Invalid saved area response. Draft retained.');
 const bytes=new TextEncoder().encode(value.document_json),digest=await crypto.subtle.digest('SHA-256',bytes),hash=Array.from(new Uint8Array(digest),b=>b.toString(16).padStart(2,'0')).join('');
 if(hash!==value.document_sha256)throw Error('Saved document identity mismatch. Draft retained.');
 const document=JSON.parse(value.document_json),result=checkResult('validate',{...value,document,geometry:document.geometry});
 if(value.committed_revision!==undefined&&(!Number.isSafeInteger(value.committed_revision)||value.committed_revision<1||value.committed_revision>value.revision))throw Error('Invalid save acknowledgement. Draft retained.');
 return {...value,...result};
}
export function savedPage(value:any):SavedPage{
 if(!Array.isArray(value?.items)||value.items.length>20||value.items.some((v:any)=>!uuid.test(v.id)||!Number.isSafeInteger(v.revision)||v.revision<1)||new Set(value.items.map((v:any)=>v.id)).size!==value.items.length||(value.next_after!==undefined&&!uuid.test(value.next_after)))throw Error('Invalid saved area list.');
 return value;
}
