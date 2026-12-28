// Asking for saved places and checking the answers: refused is anything the contract does not declare. It arrives with the
// first signed-in read, because a visitor who is signed out never needs it.
import {boundedResponse} from '../net/read-bounded';
import {bytes,LABEL_BYTES,PlaceFailure,validPoint,validRef,type Place,type PlaceReceipt,type PlaceWrite} from './api';
import {anySignal} from '../signals';

const PAGES=10,PAGE=50,TIMEOUT_MS=6500,BYTES=65536;
const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const stamp=/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}Z$/;
const invalid=()=>new PlaceFailure(200,'INVALID_RESPONSE');
const whole=(n:unknown)=>Number.isSafeInteger(n)&&(n as number)>=1;
const id=(v:unknown):v is string=>typeof v==='string'&&uuid.test(v);
function object(value:unknown,required:string[],optional:string[]=[]):Record<string,unknown>{
 if(typeof value!=='object'||value===null||Array.isArray(value))throw invalid();
 const keys=Object.keys(value);
 if(required.some(k=>!keys.includes(k))||keys.some(k=>!required.includes(k)&&!optional.includes(k)))throw invalid();
 return value as Record<string,unknown>;
}
const validLabel=(v:unknown)=>typeof v==='string'&&v.trim()!==''&&bytes(v)<=LABEL_BYTES&&!/[\p{Cc}\p{Cs}]/u.test(v);
export function checkPlace(value:unknown):Place{
 const p=object(value,['id','revision','label','kind','point','created_at','updated_at'],['feature_ref']);
 if(!id(p.id)||!whole(p.revision)||!validLabel(p.label)||!['home','work','starred'].includes(p.kind as string)||!validPoint(p.point)||
  'feature_ref' in p&&!validRef(p.feature_ref)||[p.created_at,p.updated_at].some(t=>typeof t!=='string'||!stamp.test(t)))throw invalid();
 return p as unknown as Place;
}
export function checkPage(value:unknown):{items:Place[];next_after?:string}{
 const p=object(value,['items'],['next_after']);
 if(!Array.isArray(p.items)||p.items.length>PAGE||'next_after' in p&&!id(p.next_after))throw invalid();
 return {items:p.items.map(checkPlace),...(p.next_after?{next_after:p.next_after as string}:{})};
}
export function checkReceipt(value:unknown):PlaceReceipt{
 const r=object(value,['event_id','resource_id','revision','epoch']);
 if(!id(r.event_id)||!id(r.resource_id)||!whole(r.revision)||!whole(r.epoch))throw invalid();
 return r as unknown as PlaceReceipt;
}
async function request(path:string,signal:AbortSignal,init:RequestInit):Promise<unknown>{
 const limit=anySignal([signal,AbortSignal.timeout(TIMEOUT_MS)]);
 let response:Response,text:string;
 try{
  response=await fetch(import.meta.env.BASE_URL+'api/v1/places'+path,{...init,credentials:'same-origin',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer',signal:limit});
  text=await boundedResponse(response,limit,BYTES);
 }catch{throw new PlaceFailure(0,limit.aborted?'CANCELLED':'UNREACHABLE');}
 let value:any;try{value=JSON.parse(text);}catch{value=undefined;}
 // The resource answers {error:{code}}; the session guard in front of it answers {code}.
 if(response.status!==200){const code=value?.error?.code??value?.code;throw new PlaceFailure(response.status,typeof code==='string'&&/^[A-Z_]{1,64}$/.test(code)?code:'UNAVAILABLE');}
 const cache=(response.headers.get('Cache-Control')??'').toLowerCase().split(',').map(v=>v.trim());
 if(value===undefined||!cache.includes('private')||!cache.includes('no-store')||cache.includes('public'))throw invalid();
 return value;
}
/** Every active place, page by page. Ten pages hold the limit of 500. */
export async function listPlaces(signal:AbortSignal):Promise<Place[]>{
 const places:Place[]=[],seen=new Set<string>();let after='';
 for(let n=0;n<PAGES;n++){
  const page=checkPage(await request('?limit='+PAGE+(after?'&after='+after:''),signal,{method:'GET',headers:{Accept:'application/json'}}));
  for(const place of page.items){if(seen.has(place.id))throw invalid();seen.add(place.id);places.push(place);}
  if(!page.next_after)break;
  if(page.next_after<=after)throw invalid();
  after=page.next_after;
 }
 return places;
}
export async function writePlace(write:PlaceWrite,csrf:string,signal:AbortSignal):Promise<PlaceReceipt>{
 return checkReceipt(await request(write.path,signal,{method:write.method,body:write.body,
  headers:{Accept:'application/json','Content-Type':'application/json','X-CSRF-Token':csrf,'Idempotency-Key':write.key,...(write.etag?{'If-Match':write.etag}:{})}}));
}
