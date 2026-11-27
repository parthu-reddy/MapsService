import {useEffect,useRef,useState} from 'react';
import type {DirectionSet} from './directions';
import {createSavedRoute,mutateSavedRoute,type RouteMutation} from './saved-route';

export function SaveSelection({set,alternative,onSaved}:{set:DirectionSet;alternative:number;onSaved:(id:string)=>void}){
 const [name,setName]=useState(''),[busy,setBusy]=useState(false),[message,setMessage]=useState('Save the exact selected route. Reloading will not recalculate it.'),[retry,setRetry]=useState(false),[saved,setSaved]=useState(false);
 const pending=useRef<RouteMutation|null>(null),work=useRef<AbortController|null>(null),epoch=useRef(0);
 useEffect(()=>()=>{epoch.current++;work.current?.abort();},[]);
 async function save(){
  try{pending.current??=createSavedRoute(set,alternative,name);}catch(e){setMessage((e as Error).message);return;}
  work.current?.abort();const token=++epoch.current,controller=new AbortController();work.current=controller;setBusy(true);setRetry(true);setMessage('Saving selected path…');const timer=setTimeout(()=>controller.abort(),6500);
  try{const id=await mutateSavedRoute(pending.current,controller.signal);if(token!==epoch.current)return;pending.current=null;setRetry(false);setSaved(true);setMessage('Selected path saved. Reference: '+id);onSaved(id);}
  catch(e){if(token===epoch.current)setMessage(controller.signal.aborted?'Save interrupted. Retry the same save to recover its result.':(e as Error).message);}
  finally{clearTimeout(timer);if(token===epoch.current)setBusy(false);}
 }
 if(!set.save_selection)return <p>Saving is unavailable for this calculation.</p>;
 return <section aria-label="Save selected route"><label>Route name<input aria-label="New saved route name" maxLength={256} value={name} disabled={busy||retry||saved} onChange={e=>setName(e.target.value)}/></label><button disabled={busy||saved||!name.trim()} onClick={()=>void save()}>{retry?'Retry selected route save':'Save selected route'}</button><button disabled={!busy} onClick={()=>{epoch.current++;work.current?.abort();setBusy(false);setMessage('Save interrupted. Retry the same save to recover its result.');}}>Cancel selected route save</button><p role="status" aria-label="Selected route save status">{message}</p></section>;
}
