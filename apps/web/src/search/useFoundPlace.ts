import {useEffect,useRef,useState} from 'react';
import {checkSearchPage,discoveryRequest,sameFeature,type SearchFeature,type SearchPage,type SearchRelease} from '../map/discovery';
import {RequestEpoch,type PublicSelection} from '../map/model';
import type {ReleaseClient} from '../map/release';
import {addressLine} from './results';
import {remember} from './recents';

/** A place to open: its id, and what it was when the visitor saw it, where they did. */
export type Wanted={id:string;ref?:{release:string;index:string};same?:{feature:SearchFeature;release:SearchRelease}};
/** `chosen` from a search, `pointed` at from a dropped pin, `restored` from a link, or `saved`: one of the account's own
 * places, which is neither remembered as a search nor fitted, since its caller moves the map. */
export type How='chosen'|'pointed'|'restored'|'saved';
export type Found={sequence:number;id:string;fit:boolean;saved:boolean;loading:boolean;message:string;place?:{feature:SearchFeature;page:SearchPage;ref:NonNullable<PublicSelection['search']>}};

/** The one place found by a search that the place level shows. It lives only here: not in history, and its public
 * reference only while it is shown. */
export function useFoundPlace(release:ReleaseClient|undefined,onSelection:(value:PublicSelection['search'])=>void){
 const [found,setFound]=useState<Found|null>(null);
 const epoch=useRef(new RequestEpoch()),abort=useRef<AbortController|null>(null),timer=useRef<ReturnType<typeof setTimeout>|undefined>(undefined);
 function stop(){const token=epoch.current.next();abort.current?.abort();clearTimeout(timer.current);return token;}
 function drop(){stop();onSelection(undefined);setFound(null);}
 function cancel(){stop();setFound(old=>old&&{...old,loading:false,message:'Search cancelled.'});}
 async function open({id,ref,same}:Wanted,how:How){
  const token=stop(),c=new AbortController(),shown={sequence:token,id,fit:how==='chosen'||how==='pointed',saved:how==='saved'};abort.current=c;onSelection(undefined);
  const end=(message:string,place?:Found['place'])=>setFound({...shown,loading:false,message,place});
  setFound({...shown,loading:true,message:'Searching…'});
  timer.current=setTimeout(()=>{if(epoch.current.current(token)){stop();end('Search timed out. Try again.');}},8000);
  try{
   const page=checkSearchPage(await discoveryRequest<SearchPage>('features/'+id,new URLSearchParams({lang:'en'}),c.signal,release),same?.release);
   if(!epoch.current.current(token))return;
   const feature=page.features[0];
   if(ref&&(page.release.release_id!==ref.release||page.release.index_release!==ref.index||page.features.length!==1||feature.id!==id))throw Error('The selected search release changed. Search again.');
   if(page.features.length!==1||feature.id!==id||same&&!sameFeature(same.feature,feature))throw Error('This result changed. Submit again before choosing it.');
   const current={id,release:page.release.release_id,index:page.release.index_release};
   if(how==='chosen')remember({text:feature.label.text,place:{id,label:feature.label.text,secondary:addressLine(feature.address)}});
   // A saved place is private, so its reference never becomes the public selection a link or the tab keeps.
   if(how!=='saved')onSelection(current);
   end(how==='restored'?'Public selection restored from its current source response.':'Source result selected. Confidence is unassessed; this is not a verified delivery address.',{feature,page,ref:current});
  }catch(e){if(epoch.current.current(token))end(e instanceof Error?e.message:'Search is unavailable. Try again.');}
  finally{if(epoch.current.current(token))clearTimeout(timer.current);}
 }
 useEffect(()=>()=>{stop();},[]);
 return {found,open,drop,cancel};
}
