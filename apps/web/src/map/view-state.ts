import {parseView,viewLink,type View,type Filters,type PublicSelection,type MapScope} from './model';
// References only. Rehydration always refetches current permitted data; payloads,
// drafts, labels, search text, routes, tokens and geolocation are never stored.
const key=()=>`maps.public-view.v1:${location.pathname}`;
export function recalledView(){try{return sessionStorage.getItem(key())??'';}catch{return '';}}
export function rememberView(view:View,filters:Filters,selection:PublicSelection,mapScope?:MapScope){try{sessionStorage.setItem(key(),new URL(viewLink(location.href,view,filters,selection,mapScope)).search);}catch{/* storage disabled: the explicit link remains available */}}
export function forgetView(){try{sessionStorage.removeItem(key());}catch{/* storage may be disabled */}}
export function readPrivateReference(kind:'area'|'route'|'road'):string|null{try{if(location.search)return null;const id=sessionStorage.getItem(`maps.${kind}-ref.v1:${location.pathname}`);return id&&/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(id)?id:null;}catch{return null;}}
export function rememberPrivateReference(kind:'area'|'route'|'road',id:string|null){try{const k=`maps.${kind}-ref.v1:${location.pathname}`;if(id&&/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(id))sessionStorage.setItem(k,id);else sessionStorage.removeItem(k);}catch{/* no private payload fallback */}}
export {parseView};
