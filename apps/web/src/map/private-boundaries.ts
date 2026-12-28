import {boundedResponse} from '../net/read-bounded';
export type BoundaryPoint=[number,number];
export type BoundaryMatches={items:{id:string;revision:number}[];next_after?:string};
const uuid=/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
export function boundaryPoint(value:unknown):BoundaryPoint{
 if(!Array.isArray(value)||value.length!==2||!value.every(v=>typeof v==='number'&&Number.isFinite(v))||Math.abs(value[0])>180||Math.abs(value[1])>90)throw Error('Choose valid longitude and latitude.');
 return [value[0],value[1]];
}
export function boundaryPage(value:any,after?:string):BoundaryMatches{
 if(!Array.isArray(value?.items)||value.items.length>20||after!==undefined&&!uuid.test(after))throw Error('Invalid boundary matches.');
 let previous=after??'';
 const items=value.items.map((item:any)=>{if(typeof item?.id!=='string'||!uuid.test(item.id)||item.id<=previous||!Number.isSafeInteger(item.revision)||item.revision<1)throw Error('Invalid boundary matches.');previous=item.id;return {id:item.id as string,revision:item.revision as number};});
 if(value.next_after!==undefined&&(!items.length||value.next_after!==previous))throw Error('Invalid boundary continuation.');
 return {items,...(value.next_after?{next_after:value.next_after}:{})};
}
export async function boundaryMatches(point:BoundaryPoint,after:string|undefined,signal:AbortSignal):Promise<BoundaryMatches>{
 const [lon,lat]=boundaryPoint(point);if(after!==undefined&&!uuid.test(after))throw Error('Invalid boundary continuation.');
 const query=new URLSearchParams({lon:String(lon),lat:String(lat),limit:'20',...(after?{after}:{})});
 const response=await fetch(new URL('api/v1/areas/at-point?'+query,new URL(import.meta.env.BASE_URL,location.origin)),{signal,credentials:'same-origin',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer',headers:{Accept:'application/json'}});
 const policy=response.headers.get('Cache-Control')?.toLowerCase().split(',').map(v=>v.trim())??[];
 if(response.ok&&(!policy.includes('private')||!policy.includes('no-store'))){await response.body?.cancel();throw Error('Permitted area lookup has an unsafe cache policy.');}
 const raw=await boundedResponse(response,signal,65536);if(!response.ok)throw Error('Permitted area lookup is unavailable.');
 return boundaryPage(JSON.parse(raw),after);
}

export type ResourceMatches={items:{id:string;kind:'area';label:string;revision:number}[];next_cursor?:string};
export function resourcePage(value:any):ResourceMatches{
 if(!Array.isArray(value?.items)||value.items.length>20||value.items.some((item:any)=>typeof item?.id!=='string'||!uuid.test(item.id)||item.kind!=='area'||typeof item.label!=='string'||new TextEncoder().encode(item.label).length>16384||!Number.isSafeInteger(item.revision)||item.revision<1)||new Set(value.items.map((item:any)=>item.id)).size!==value.items.length||value.next_cursor!==undefined&&(typeof value.next_cursor!=='string'||!/^[A-Za-z0-9_-]{1,5500}$/.test(value.next_cursor)))throw Error('Invalid private search results.');
 return {items:value.items.map(({id,kind,label,revision}:ResourceMatches['items'][number])=>({id,kind,label,revision})),...(value.next_cursor?{next_cursor:value.next_cursor}:{})};
}
export async function resourceMatches(query:string,cursor:string|undefined,signal:AbortSignal):Promise<ResourceMatches>{
 if(new TextEncoder().encode(query).length>128||cursor!==undefined&&!/^[A-Za-z0-9_-]{1,5500}$/.test(cursor))throw Error('Use a shorter private search.');
 const params=new URLSearchParams({q:query,kind:'area',limit:'20',...(cursor?{cursor}:{})});
 const response=await fetch(new URL('api/v1/search/resources?'+params,new URL(import.meta.env.BASE_URL,location.origin)),{signal,credentials:'same-origin',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer',headers:{Accept:'application/json'}});
 const policy=response.headers.get('Cache-Control')?.toLowerCase().split(',').map(v=>v.trim())??[];
 if(response.ok&&(!policy.includes('private')||!policy.includes('no-store'))){await response.body?.cancel();throw Error('Private search cache policy unavailable.');}
 const raw=await boundedResponse(response,signal,1048576);if(!response.ok)throw Error('Private search unavailable. Check current access and try again.');
 return resourcePage(JSON.parse(raw));
}
