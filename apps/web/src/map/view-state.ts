import {pageLeaving} from '../page-leaving';
import {parseView,viewLink,type View,type Filters,type PublicSelection,type MapScope} from './model';
// References only. Rehydration always refetches current permitted data; payloads,
// drafts, labels, search text, routes, tokens and geolocation are never stored.
const key=()=>`maps.public-view.v1:${location.pathname}`;
export function recalledView(){try{return sessionStorage.getItem(key())??'';}catch{return '';}}
export function rememberView(view:View,filters:Filters,selection:PublicSelection,mapScope?:MapScope){try{sessionStorage.setItem(key(),new URL(viewLink(location.href,view,filters,selection,mapScope)).search);}catch{/* storage disabled: the explicit link remains available */}}
export function forgetView(){try{sessionStorage.removeItem(key());}catch{/* storage may be disabled */}}
type PrivateReferenceKind='area'|'route'|'road';
const privateReferenceKey=(kind:PrivateReferenceKind)=>`maps.${kind}-ref.v1:${location.pathname}`;
const privateReferenceID=/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;

export function readPrivateReference(kind:PrivateReferenceKind):string|null{
 try{
  if(location.search)return null;
  const id=sessionStorage.getItem(privateReferenceKey(kind));
  return id&&privateReferenceID.test(id)?id:null;
 }catch{return null;}
}

export function rememberPrivateReference(kind:PrivateReferenceKind,id:string|null){
 try{
  const key=privateReferenceKey(kind);
  if(id&&privateReferenceID.test(id))sessionStorage.setItem(key,id);
  else sessionStorage.removeItem(key);
 }catch{/* no private payload fallback */}
}
// After a restore that failed: forget the item, unless the page is leaving and the reloaded one should try again.
export function dropUnavailableReference(kind:PrivateReferenceKind){if(!pageLeaving())rememberPrivateReference(kind,null);}
export {parseView};
