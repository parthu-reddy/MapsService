import {useEffect,useRef} from 'react';
import {oursFor,type BusinessPlace} from './business-places';

/** An old link can name an open place that stands for one of ours by now: then our card opens in its place. `wanted` is
 * undefined where there is nothing to ask, and `onFound` decides whether its card is still the one on the screen. */
export function useLinkedPlace(wanted:string|undefined,onFound:(place:BusinessPlace)=>void,find=oursFor){
 const newest=useRef(onFound);newest.current=onFound;
 useEffect(()=>{
  if(!wanted)return;
  const stop=new AbortController();
  void find(wanted,stop.signal).then(place=>{if(place&&!stop.signal.aborted)newest.current(place);});
  return()=>stop.abort();
 },[wanted,find]);
}
