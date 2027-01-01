import {boundedBytes} from '../net/read-bounded';
import {onlineTimeout,sendOnline} from '../online';
import {anySignal} from '../signals';
import {lonLat} from './discovery';
import {askedBox,holds,MOST,placesIn,WAIT_MS,type Box} from './places-in-view';

/** A place of the Food Delivery platform that can be booked: public facts that change slowly. What it costs and when it is
 * free is asked when it is opened. `open_place_id` is the same business in the open map data, confirmed by a person. */
export type BusinessPlace={id:string;kind:string;name:string;categories:string[];point:[number,number];time_zone:string;hours:{day:number;opens:string;closes:string}[];open_place_id?:string};
export type BusinessPage={places:BusinessPlace[];total:number;state:'current'|'list_kept'};
/** `off`: this Maps has none. `hidden`: the list is too old to be shown. Anything else is a trouble on the way. */
export class NoBusinessPlaces extends Error{
 readonly why:'off'|'hidden'|'failed';
 constructor(why:'off'|'hidden'|'failed'){super(why);this.why=why;}
}

const ID=/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/,CODE=/^[A-Z][A-Z0-9_]{0,39}$/;
export function checkBusinessPage(page:BusinessPage):BusinessPage{
 const seen=new Set<string>(),bad=()=>{throw new NoBusinessPlaces('failed');};
 if(!page||!Array.isArray(page.places)||page.places.length>MOST||!Number.isSafeInteger(page.total)||page.total<page.places.length)bad();
 for(const p of page.places){
  if(typeof p?.id!=='string'||!ID.test(p.id)||seen.has(p.id)||typeof p.name!=='string'||!p.name.trim()||p.name.length>400||typeof p.kind!=='string'||!CODE.test(p.kind)||!Array.isArray(p.categories)||!p.categories.every(c=>CODE.test(c))||
   !Array.isArray(p.point)||p.point.length!==2||!lonLat(p.point[0],p.point[1])||p.open_place_id!==undefined&&typeof p.open_place_id!=='string')bad();
  seen.add(p.id);
 }
 return page;
}
/** Asks Maps' own server; it answers from its copy, so neither the map nor the platform waits for the other. */
export async function askBusinessPlaces(params:URLSearchParams,signal:AbortSignal):Promise<BusinessPage>{
 const limit=new AbortController(),end=onlineTimeout(()=>limit.abort(),8000),either=anySignal([signal,limit.signal]);
 try{
  const response=await sendOnline(()=>fetch(import.meta.env.BASE_URL+'api/v1/marketplace/map-places?'+params,{signal:either,credentials:'omit',redirect:'error',referrerPolicy:'no-referrer',headers:{Accept:'application/json'}}),either);
  if(!response.ok){void response.body?.cancel();throw new NoBusinessPlaces(response.status===404?'off':response.status===503?'hidden':'failed');}
  return checkBusinessPage(JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(await boundedBytes(response,524288,()=>new NoBusinessPlaces('failed'),either))));
 }finally{end();}
}

/** The ids in the open map data that these places stand for. */
export const linkedTo=(places:readonly BusinessPlace[]):ReadonlySet<string>=>new Set(places.flatMap(place=>place.open_place_id??[]));
/** `more`: the answer left places out. `on`: this Maps has services, whether or not there are any here. */
export type Ours={places:readonly BusinessPlace[];more:boolean;on:boolean};
export type LookingAtOurs={box:Box;/** A choice of groups shows only those groups, so ours are not there. */wanted:boolean};
export const NONE:Ours={places:[],more:false,on:false};
/** Half the side of the small box that is asked about in a view too wide to list, only to learn whether there are services. */
const PROBE=.005;
/** An answer is used again for the views inside it this long; a place that is gone stays away this long, until the copy knows. */
export const FRESH_MS=60_000,GONE_MS=180_000;

/** Keeps our places of the view, apart from the open ones: its own question, its own answer. It waits and rounds as the
 * other one does. What is shown stays until the next answer, also when that one fails; only a list that the server itself
 * calls too old takes it off the map. */
export function createBusinessPlaces({ask,onChange,now=()=>performance.now()}:{ask:(params:URLSearchParams,signal:AbortSignal)=>Promise<BusinessPage>;onChange:(state:Ours)=>void;now?:()=>number}){
 let state=NONE,latest=0,off=false,known=false,timer:ReturnType<typeof setTimeout>|undefined,flight:AbortController|undefined,answered:{box:Box;more:boolean;at:number}|null=null;
 const gone=new Map<string,number>();
 const report=(places:Ours['places'],more=false)=>{const on=known&&!off;if(places.length||state.places.length||more!==state.more||on!==state.on){state={places,more,on};onChange(state);}};
 const left=(places:readonly BusinessPlace[])=>places.filter(place=>!(now()-(gone.get(place.id)??-Infinity)<GONE_MS));
 function stop(){latest++;clearTimeout(timer);flight?.abort();flight=undefined;}
 async function send(token:number,box:Box,probe=false){
  const {signal}=flight=new AbortController();
  try{
   const page=await ask(new URLSearchParams({bbox:box.join(','),limit:probe?'1':String(MOST)}),signal);
   if(token!==latest)return;
   known=true;if(probe){report([]);return;}
   const more=page.total>page.places.length;
   answered={box,more,at:now()};report(left(page.places),more);
  }catch(error){
   if(token!==latest)return;
   answered=null;
   if(!(error instanceof NoBusinessPlaces)||error.why==='failed')return;
   known=true;off=error.why==='off';report([]);
  }
 }
 return {
  look({box,wanted}:LookingAtOurs){
   stop();if(off)return;
   const asked=wanted?askedBox(box):null;
   if(!asked){
    answered=null;report([]);if(known)return;
    const token=latest,x=(box[0]+box[2])/2,y=(box[1]+box[3])/2;
    timer=setTimeout(()=>void send(token,[x-PROBE,y-PROBE,x+PROBE,y+PROBE].map(n=>Number(n.toFixed(3))) as Box,true),WAIT_MS);
    return;
   }
   if(answered&&now()-answered.at<FRESH_MS&&(answered.more?answered.box.join()===asked.join():holds(answered.box,asked)))return;
   const token=latest;timer=setTimeout(()=>void send(token,asked),WAIT_MS);
  },
  /** The live service said that this place is not available: its pin goes at once. */
  gone(id:string){gone.set(id,now());if(state.places.some(place=>place.id===id))report(left(state.places),state.more);},
  stop,
 };
}

export type NamedState={text:string;places:readonly BusinessPlace[]};
const UNNAMED:NamedState={text:'',places:[]};
export const NAME_WAIT_MS=120;
/** Ours for a name that is typed, at most three. It is its own question: when it fails or is late, the other suggestions are
 * there all the same. */
export function createNamedPlaces({ask,onChange}:{ask:(params:URLSearchParams,signal:AbortSignal)=>Promise<BusinessPage>;onChange:(state:NamedState)=>void}){
 let latest=0,off=false,timer:ReturnType<typeof setTimeout>|undefined,flight:AbortController|undefined,shown=UNNAMED;
 const report=(next:NamedState)=>{if(next.places.length||shown.places.length){shown=next;onChange(next);}};
 function stop(){latest++;clearTimeout(timer);flight?.abort();flight=undefined;}
 async function send(token:number,text:string,params:URLSearchParams){
  const {signal}=flight=new AbortController();
  let places:readonly BusinessPlace[]=[];
  try{places=(await ask(params,signal)).places;}catch(error){off=error instanceof NoBusinessPlaces&&error.why==='off';}
  if(token===latest)report({text,places});
 }
 return {
  /** `near` says roughly where the map is, as the other question does. */
  type(text:string,near:Record<string,string>){
   stop();
   const q=text.trim().replace(/\s+/g,' ');
   // Two letters or more, and not a code or a pair of numbers.
   if(off||(q.match(/\p{L}/gu)?.length??0)<2||q.length>200){report(UNNAMED);return;}
   // While the text only grows, what no longer fits goes with the next answer.
   if(!shown.text||!q.toLowerCase().startsWith(shown.text.toLowerCase()))report(UNNAMED);
   const token=latest;timer=setTimeout(()=>void send(token,q,new URLSearchParams({q,limit:'3',...near})),NAME_WAIT_MS);
  },
  clear(){stop();report(UNNAMED);},
  stop,
 };
}
/** Our place that stands for a place of the open map data, for a link or a row made before the two were joined. */
export async function oursFor(openID:string,signal:AbortSignal,ask=askBusinessPlaces):Promise<BusinessPlace|null>{
 try{return (await ask(new URLSearchParams({open:openID}),signal)).places[0]??null;}catch{return null;}
}

export type BusinessFeature={type:'Feature';geometry:{type:'Point';coordinates:[number,number]};properties:{id:string;name:string}};
/** As the map draws them. The chosen one is drawn by its card. */
export const businessFeatures=(places:readonly BusinessPlace[],chosen:string|null):BusinessFeature[]=>places.flatMap(place=>place.id===chosen?[]:[{type:'Feature' as const,geometry:{type:'Point' as const,coordinates:place.point},properties:{id:place.id,name:place.name}}]);
export const oursIn=(places:readonly BusinessPlace[],box:Box)=>placesIn(places,box);
