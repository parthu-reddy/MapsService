import {useEffect,useMemo,useState,useSyncExternalStore} from 'react';
import {usePrivateScope,useSession} from '../Session';
import {PlacesStore} from './store';

const SHOWN='maps.show-places.v1';
function remembered(){try{return localStorage.getItem(SHOWN)!=='false';}catch{return true;}}

/** The places of the signed-in account, loaded once it is signed in, and whether their stars are on the map. */
export function usePlaces(){
 const {session,controller}=useSession();
 const [store]=useState(()=>new PlacesStore(controller));
 usePrivateScope({clear:store.clear,validate:store.validate},'saved_places');
 const state=useSyncExternalStore(store.subscribe,store.getSnapshot);
 const signedIn=!!session?.authenticated,subject=session?.subject;
 useEffect(()=>{if(signedIn&&store.getSnapshot().status==='idle')void store.load();},[store,signedIn,subject]);
 const [shown,setShown]=useState(remembered);
 const show=(on:boolean)=>{setShown(on);try{localStorage.setItem(SHOWN,String(on));}catch{/* storage disabled: kept for this page */}};
 const byKind=useMemo(()=>({home:state.places.find(p=>p.kind==='home'),work:state.places.find(p=>p.kind==='work'),
  starred:state.places.filter(p=>p.kind==='starred').sort((a,b)=>a.label.localeCompare(b.label))}),[state.places]);
 return {store,state,signedIn,shown,show,...byKind};
}
export type Places=ReturnType<typeof usePlaces>;
