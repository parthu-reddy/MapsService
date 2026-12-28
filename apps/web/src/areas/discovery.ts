import {boundedResponse} from '../net/read-bounded';
import {AreaFailure} from './saved';

export type AreaSummary={id:string;kind:'area';revision:number;label:string;label_truncated?:boolean};
export type AreaDiscovery={items:AreaSummary[];next_cursor?:string};
const uuid=/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/;
const cursor=(v:unknown):v is string=>typeof v==='string'&&v.length>0&&v.length<=4096&&/^[A-Za-z0-9_-]+$/.test(v);
export function areaDiscovery(value:any):AreaDiscovery{
 if(!value||typeof value!=='object'||Array.isArray(value)||Object.keys(value).some(k=>!['items','next_cursor'].includes(k))||!Array.isArray(value.items)||value.items.length>20||value.items.some((item:any)=>!item||typeof item!=='object'||Array.isArray(item)||Object.keys(item).some(k=>!['id','kind','revision','label','label_truncated'].includes(k))||!uuid.test(item.id)||item.kind!=='area'||!Number.isSafeInteger(item.revision)||item.revision<1||typeof item.label!=='string'||new TextEncoder().encode(item.label).length>256||item.label_truncated!==undefined&&typeof item.label_truncated!=='boolean')||new Set(value.items.map((item:AreaSummary)=>item.id)).size!==value.items.length||value.next_cursor!==undefined&&(!cursor(value.next_cursor)||value.items.length===0))throw Error('Saved area search returned an invalid page.');
 return value;
}
// Opaque continuation bytes contain a fresh nonce and are not a page identity.
export function sameAreaDiscovery(a:AreaDiscovery,b:AreaDiscovery){return JSON.stringify(a.items)===JSON.stringify(b.items)&&!!a.next_cursor===!!b.next_cursor;}
export function areaSearchQuery(query:string,after:string|undefined):URLSearchParams{
 if(new TextEncoder().encode(query).length>128||/[\u0000-\u001f\u007f]/.test(query)||new TextDecoder().decode(new TextEncoder().encode(query))!==query)throw Error('Use a shorter area name without control characters.');
 if(after!==undefined&&!cursor(after))throw Error('Saved area search continuation is unavailable.');
 const params=new URLSearchParams({q:query,limit:'20'});if(after)params.set('cursor',after);return params;
}
export async function findSavedAreas(query:string,after:string|undefined,signal:AbortSignal):Promise<AreaDiscovery>{
 const params=areaSearchQuery(query,after);
 const response=await fetch(new URL('api/v1/search/resources?'+params,new URL(import.meta.env.BASE_URL,location.origin)),{credentials:'same-origin',cache:'no-store',signal});
 if(!response.ok){void response.body?.cancel().catch(()=>{});throw new AreaFailure(response.status,'Saved area search is unavailable.');}
 const cache=(response.headers.get('Cache-Control')??'').toLowerCase().split(',').map(v=>v.trim());
 if(!cache.includes('private')||!cache.includes('no-store')||cache.includes('public')||response.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase()!=='application/json'){void response.body?.cancel().catch(()=>{});throw Error('Saved area search is unavailable.');}
 const result=areaDiscovery(JSON.parse(await boundedResponse(response,signal,1024*1024)));
 if(after&&result.next_cursor===after)throw Error('Saved area search repeated its continuation.');
 return result;
}
