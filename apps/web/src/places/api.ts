import {LABEL} from '../shell/copy';

/** Saved places as the contract has them: what the page keeps and sends. Its reads and answers are in requests.ts. */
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
const featureRef=/^osm:(node|way|relation):[1-9][0-9]{0,18}$/;
export const bytes=(text:string)=>new TextEncoder().encode(text).length;
export const validRef=(ref:unknown):ref is string=>typeof ref==='string'&&featureRef.test(ref);
export const validPoint=(p:unknown):p is [number,number]=>Array.isArray(p)&&p.length===2&&p.every(Number.isFinite)&&Math.abs(p[0])<=180&&Math.abs(p[1])<=90;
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
const tag=(place:{id:string;revision:number})=>`"place:${place.id}:${place.revision}"`;
export const createWrite=(input:PlaceInput):PlaceWrite=>({method:'POST',path:'',key:crypto.randomUUID(),body:JSON.stringify(input)});
export const replaceWrite=(place:Place,input:PlaceInput):PlaceWrite=>({method:'PUT',path:'/'+place.id,key:crypto.randomUUID(),etag:tag(place),body:JSON.stringify(input)});
export const archiveWrite=(place:{id:string;revision:number},action:'archive'|'restore'='archive'):PlaceWrite=>({method:'POST',path:'/'+place.id+'/'+action,key:crypto.randomUUID(),etag:tag(place),body:'{}'});
