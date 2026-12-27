import {useEffect,useRef,useState} from 'react';
import {checkSearchPage,discoveryRequest,sameFeature,type SearchFeature,type SearchPage,type SearchRelease} from '../map/discovery';
import {RequestEpoch,type PublicSelection} from '../map/model';
import type {ReleaseClient} from '../map/release';
import {addressLine} from './results';
import {COPY,LABEL} from '../shell/copy';
import {onlineTimeout} from '../online';

/** A place to open: its id, and what it was when the visitor saw it, where they did. */
export type Kind={category:string;group:string};
export type Wanted={id:string;name?:string;/** What the row or the mark that was pressed called it. The source's own kind can say less. */kind?:Kind;ref?:{release:string;index:string};same?:{feature:SearchFeature;release:SearchRelease}};
/** `chosen` from a search, `tapped` on the map, `pointed` at from a dropped pin, `restored` from a link, or `saved`: one of the account's own
 * places, which is neither remembered as a search nor fitted, since its caller moves the map. */
export type How='chosen'|'tapped'|'pointed'|'restored'|'saved';
export type Found={sequence:number;id:string;name:string;kind?:Kind;fit:boolean;saved:boolean;loading:boolean;message:string;place?:{feature:SearchFeature;page:SearchPage;ref:NonNullable<PublicSelection['search']>}};

/** The one place found by a search that the place level shows. It lives only here: not in history, and its public
 * reference only while it is shown. */
export function useFoundPlace(release:ReleaseClient|undefined,onSelection:(value:PublicSelection['search'])=>void){
 const [found,setFound]=useState<Found|null>(null);
 const epoch=useRef(new RequestEpoch()),abort=useRef<AbortController|null>(null),timer=useRef<(()=>void)|undefined>(undefined);
 function stop(){const token=epoch.current.next();abort.current?.abort();timer.current?.();return token;}
 function drop(){stop();onSelection(undefined);setFound(null);}
 function cancel(){stop();setFound(old=>old&&{...old,loading:false,message:COPY.search.cancelled});}
 async function open({id,name='',kind,ref,same}:Wanted,how:How){
  const token=stop(),c=new AbortController(),shown={sequence:token,id,name,kind,fit:how==='chosen'||how==='pointed',saved:how==='saved'};abort.current=c;onSelection(undefined);
  const end=(message:string,place?:Found['place'])=>setFound({...shown,loading:false,message,place});
  setFound({...shown,loading:true,message:LABEL.searching});
  timer.current=onlineTimeout(()=>{if(epoch.current.current(token)){stop();end(COPY.search.timedOut);}},8000);
  try{
   const page=checkSearchPage(await discoveryRequest<SearchPage>('features/'+id,new URLSearchParams({lang:'en'}),c.signal,release),same?.release);
   if(!epoch.current.current(token))return;
   const feature=page.features[0];
   if(ref&&(page.release.release_id!==ref.release||page.release.index_release!==ref.index||page.features.length!==1||feature.id!==id))throw Error(COPY.search.releaseChanged);
   if(page.features.length!==1||feature.id!==id||same&&!sameFeature(same.feature,feature))throw Error(COPY.search.resultChanged);
   const current={id,release:page.release.release_id,index:page.release.index_release};
   // The search that chose it has brought this code already; no other opening needs it.
   if(how==='chosen')void import('./recents').then(({remember})=>remember({text:feature.label.text,place:{id,label:feature.label.text,secondary:addressLine(feature.address),kind}}),()=>{/* not kept */});
   // A saved place is private, so its reference never becomes the public selection a link or the tab keeps.
   if(how!=='saved')onSelection(current);
   end(how==='restored'?COPY.search.restored:COPY.search.selected,{feature,page,ref:current});
  }catch(e){if(epoch.current.current(token))end(e instanceof Error?e.message:COPY.search.unavailable);}
  finally{if(epoch.current.current(token))timer.current?.();}
 }
 useEffect(()=>()=>{stop();},[]);
 return {found,open,drop,cancel};
}
