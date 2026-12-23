import {boundedResponse} from '../areas/response';
import {LABEL} from '../shell/copy';

/** Saved places as the contract has them: requests, and validators that refuse anything it does not declare. */
export type PlaceKind='home'|'work'|'starred';
export type PlaceInput={label:string;kind:PlaceKind;feature_ref?:string;point:[number,number]};
export type Place=PlaceInput&{id:string;revision:number;created_at:string;updated_at:string};
export type PlaceReceipt={event_id:string;resource_id:string;revision:number;epoch:number};
/** A command kept whole, so that a retry sends the same key and the same bytes. */
export type PlaceWrite={method:'POST'|'PUT';path:string;key:string;body:string;etag?:string};
/** `status` is 0 where no answer arrived. `unknown`: the command may have been committed. */
export class PlaceFailure extends Error{
 readonly status:number;readonly code:string;
 constructor(status:number,code:string){super(code);this.name='PlaceFailure';this.status=status;this.code=code;}
 get unknown(){return this.status===0||this.status===200||this.status===499||this.status>=500;}
}
export const LABEL_BYTES=64;
const PAGES=10,PAGE=50,TIMEOUT_MS=6500,BYTES=65536;
const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const featureRef=/^osm:(node|way|relation):[1-9][0-9]{0,18}$/;
const stamp=/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}Z$/;
const bytes=(text:string)=>new TextEncoder().encode(text).length;
const invalid=()=>new PlaceFailure(200,'INVALID_RESPONSE');
const whole=(n:unknown)=>Number.isSafeInteger(n)&&(n as number)>=1;
const id=(v:unknown):v is string=>typeof v==='string'&&uuid.test(v);
function object(value:unknown,required:string[],optional:string[]=[]):Record<string,unknown>{
 if(typeof value!=='object'||value===null||Array.isArray(value))throw invalid();
 const keys=Object.keys(value);
 if(required.some(k=>!keys.includes(k))||keys.some(k=>!required.includes(k)&&!optional.includes(k)))throw invalid();
 return value as Record<string,unknown>;
}
export const validRef=(ref:unknown):ref is string=>typeof ref==='string'&&featureRef.test(ref);
export const validPoint=(p:unknown):p is [number,number]=>Array.isArray(p)&&p.length===2&&p.every(Number.isFinite)&&Math.abs(p[0])<=180&&Math.abs(p[1])<=90;
const validLabel=(v:unknown)=>typeof v==='string'&&v.trim()!==''&&bytes(v)<=LABEL_BYTES&&!/[\p{Cc}\p{Cs}]/u.test(v);
/** A label the server takes: no control characters, and at most 64 bytes without splitting a character. */
export function cutLabel(text:string,fallback=LABEL.savedPlace):string{
 let cut='',size=0;
 for(const c of text.replace(/[\p{Cc}\p{Cs}]/gu,' ').trim()){size+=bytes(c);if(size>LABEL_BYTES)break;cut+=c;}
 return cut.trim()||fallback;
}
/** The whole value of a place. A feature reference that the contract does not allow is left out. */
export function placeInput(kind:PlaceKind,label:string,point:[number,number],ref?:string):PlaceInput{
 if(!validPoint(point))throw Error(LABEL.thisPointCannotBe);
 return {label:cutLabel(label),kind,...(validRef(ref)?{feature_ref:ref}:{}),point:[point[0],point[1]]};
}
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
const tag=(place:{id:string;revision:number})=>`"place:${place.id}:${place.revision}"`;
export const createWrite=(input:PlaceInput):PlaceWrite=>({method:'POST',path:'',key:crypto.randomUUID(),body:JSON.stringify(input)});
export const replaceWrite=(place:Place,input:PlaceInput):PlaceWrite=>({method:'PUT',path:'/'+place.id,key:crypto.randomUUID(),etag:tag(place),body:JSON.stringify(input)});
export const archiveWrite=(place:{id:string;revision:number},action:'archive'|'restore'='archive'):PlaceWrite=>({method:'POST',path:'/'+place.id+'/'+action,key:crypto.randomUUID(),etag:tag(place),body:'{}'});

async function request(path:string,signal:AbortSignal,init:RequestInit):Promise<unknown>{
 const limit=AbortSignal.any([signal,AbortSignal.timeout(TIMEOUT_MS)]);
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
