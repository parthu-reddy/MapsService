import {checkSuggestPage} from '../map/asked';
import type {Suggestion,SuggestPage} from '../map/discovery';
import {readings} from './readings';
export const DEBOUNCE_MS=120,CACHE=50;
/** The centre can be the visitor's own position, so only one decimal of it (about 11 km) is ever sent. */
export const roughly=(centre?:[number,number]|null):Record<string,string>=>centre?{lon:centre[0].toFixed(1),lat:centre[1].toFixed(1)}:{};
/** `known`: the server has answered this very text, so an empty list means that we have nothing like it. */
export type TypeaheadState={text:string;items:Suggestion[];known:boolean};

export function createTypeahead({ask,onChange,available}:{ask:(params:URLSearchParams,signal:AbortSignal)=>Promise<SuggestPage>;onChange:(s:TypeaheadState)=>void;available:boolean}){
 const cache=new Map<string,Suggestion[]>();
 let timer:ReturnType<typeof setTimeout>|undefined,flight:AbortController|undefined,latest=0,shown:Suggestion[]=[],answered='';
 const report=(text:string,items:Suggestion[],key:string,known=false)=>{shown=items;answered=key;onChange({text,items,known});};
 const abort=()=>{flight?.abort();flight=undefined;};
 const stop=()=>{latest++;clearTimeout(timer);abort();};
 const cached=(id:string)=>{const items=cache.get(id);if(items){cache.delete(id);cache.set(id,items);}return items;};
 async function send(token:number,text:string,key:string,id:string,params:URLSearchParams){
  abort();
  const hit=cached(id);if(hit){report(text,hit,key,true);return;}
  const {signal}=flight=new AbortController();
  let items:Suggestion[],known=true;
  try{
   items=checkSuggestPage(await ask(params,signal)).suggestions;
   if(signal.aborted)return;
   cache.set(id,items);if(cache.size>CACHE)cache.delete(cache.keys().next().value!);
  }catch{items=[];known=false;/* busy, unavailable or invalid: no suggestions, no retry, not cached */}
  if(token===latest&&!signal.aborted)report(text,items,key,known);
 }
 function type(text:string,centre?:[number,number]|null){
  const token=++latest;clearTimeout(timer);
  const q=text.trim(),key=q.replace(/\s+/g,' ').toLowerCase();
  // Coordinates are answered by the client, so they are never sent.
  if(!available||!q||new TextEncoder().encode(q).length>64||readings(q).length){abort();report(text,[],'');return;}
  const bias=roughly(centre);
  const id=JSON.stringify([key,bias]),hit=cached(id);
  if(hit){abort();report(text,hit,key,true);return;}
  const related=!!answered&&(key.startsWith(answered)||answered.startsWith(key));
  report(text,related?shown:[],related?answered:'');
  timer=setTimeout(()=>void send(token,text,key,id,new URLSearchParams({q,limit:'8',lang:'en',...bias})),DEBOUNCE_MS);
 }
 return {type,stop};
}
