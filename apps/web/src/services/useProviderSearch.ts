import {useCallback,useEffect,useRef,useState} from 'react';
import type {ProviderSummary,SearchPage,ServiceSearch} from '@labouffe/ui/services';
import type {BusinessPlace} from '../map/business-places';
import type {MapsServices} from './api';

const TYPING_MS=400;
type Answered={asked:string;list?:ProviderSummary[];after?:string;hint?:SearchPage['hint'];words?:string};
/** What a search needs before there is anything to ask: a kind of service or some words. */
export const whatIsAsked=(search:ServiceSearch)=>!!search.category||!!search.words?.trim();
/** The found ones as pins. */
export const asPlaces=(list:readonly ProviderSummary[]):BusinessPlace[]=>list.flatMap(p=>p.providerId&&p.lat!==undefined&&p.lon!==undefined?[{id:p.providerId,kind:'SERVICE',name:p.name??'',categories:[],point:[p.lon,p.lat] as [number,number],time_zone:p.timeZone??'',hours:[]}]:[]);

/** The providers for a search around a place, page by page. Only the newest question counts, and what was found stays until
 * the next answer, so that nothing jumps while the map moves. */
export function useProviderSearch(services:Pick<MapsServices,'search'>,search:ServiceSearch,where:{lat:number;lon:number}|null){
 const wanted=where&&whatIsAsked(search)?{...search,...where}:null,key=wanted?JSON.stringify(wanted):'';
 const [answer,setAnswer]=useState<Answered>({asked:''}),[turn,setTurn]=useState(0),[more,setMore]=useState(false);
 const latest=useRef(0),words=useRef(search.words),newest=useRef(wanted);newest.current=wanted;
 useEffect(()=>{
  const token=++latest.current;setMore(false);
  if(!newest.current){setAnswer({asked:''});return;}
  const typed=words.current!==search.words;words.current=search.words;
  const ask=()=>void services.search(newest.current!).then(found=>{
   if(token!==latest.current)return;
   setAnswer(found.ok?{asked:key,list:found.value.providers??[],after:found.value.after,hint:found.value.hint}:{asked:key,words:found.words});
  });
  const timer=typed?setTimeout(ask,TYPING_MS):undefined;if(!typed)ask();
  return()=>{latest.current++;clearTimeout(timer);};
 },[services,key,turn]);
 const showMore=useCallback(()=>{
  const {after}=answer;if(!after||!newest.current)return;
  const token=latest.current;setMore(true);
  void services.search({...newest.current,after}).then(found=>{
   if(token!==latest.current)return;
   setMore(false);
   setAnswer(old=>{
    if(!found.ok)return {...old,words:found.words};
    const known=new Set(old.list?.map(p=>p.providerId));
    return {...old,words:undefined,list:[...old.list??[],...(found.value.providers??[]).filter(p=>!known.has(p.providerId))],after:found.value.after};
   });
  });
 },[services,answer]);
 const again=()=>{setAnswer(old=>({...old,asked:'',words:undefined}));setTurn(n=>n+1);};
 return {...answer,busy:!!key&&answer.asked!==key,loadingMore:more,showMore,again,
  /** A provider has left since the list was made. Where nobody else is left, the server says what to do next. */
  drop:(id:string)=>{const {list}=answer,left=list?.filter(p=>p.providerId!==id);if(!left||left.length===list!.length)return;setAnswer(old=>({...old,list:left}));if(!left.length)again();}};
}
