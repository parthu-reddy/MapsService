import {useEffect,useRef,useState} from 'react';
import type {DirectionSet} from './directions';
import {SavedRouteFailure,createSavedRoute,mutateSavedRoute,type RouteMutation} from './saved-route';
import {usePrivateScope} from '../Session';
import {discardsAccountWork} from '../session-controller';

export function SaveSelection({set,alternative,onSaved}:{set:DirectionSet;alternative:number;onSaved:(id:string)=>void}){
 const [name,setName]=useState(''),[busy,setBusy]=useState(false),[message,setMessage]=useState('Save the exact selected route. Reloading will not recalculate it.'),[retry,setRetry]=useState(false),[saved,setSaved]=useState(false);
 const pending=useRef<RouteMutation|null>(null),work=useRef<AbortController|null>(null),epoch=useRef(0);
 const [hidden,setHidden]=useState(false),owner=useRef<string|null>(null);
 const session=usePrivateScope({clear:reason=>{
  epoch.current++;work.current?.abort();setBusy(false);setHidden(true);
  if(discardsAccountWork(reason)){pending.current=null;owner.current=null;setName('');setRetry(false);setSaved(false);setMessage('Previous account route save cleared.');}
  else setMessage('Route save is hidden while access cannot be checked. Any uncertain save stays only in this tab for the same account.');
 },validate:async()=>{
  const subject=session.getSnapshot().session?.subject;
  if(owner.current&&subject!==owner.current){epoch.current++;work.current?.abort();pending.current=null;owner.current=null;setName('');setRetry(false);setSaved(false);setBusy(false);setHidden(true);setMessage('Previous account route save cleared.');}
 }},'route_save');
 async function reopen(){
  await session.refresh();const current=session.getSnapshot().session;
  if(current?.authenticated&&!session.getSnapshot().message&&(!owner.current||owner.current===current.subject)){setHidden(false);setMessage(pending.current?'Retry the same uncertain save to recover its result.':'Save the exact selected route.');}
 }
 useEffect(()=>()=>{epoch.current++;work.current?.abort();},[]);
 async function save(){
  const current=session.getSnapshot().session;if(hidden||!current?.authenticated||owner.current&&owner.current!==current.subject)return;
  owner.current=current.subject!;
  try{pending.current??=createSavedRoute(set,alternative,name);}catch(e){setMessage((e as Error).message);return;}
  work.current?.abort();const token=++epoch.current,controller=new AbortController(),started=performance.now(),run=crypto.randomUUID();work.current=controller;setBusy(true);setRetry(true);setMessage('Saving selected path…');const timer=setTimeout(()=>controller.abort(),6500);
  try{const id=await mutateSavedRoute(pending.current,controller.signal,session.mutationProof());if(token!==epoch.current||controller.signal.aborted||session.getSnapshot().session?.subject!==owner.current)return;pending.current=null;setRetry(false);setSaved(true);setMessage('Selected path saved. Reference: '+id);onSaved(id);}
  catch(e){console.info(JSON.stringify({operation:'route_save',stage:'mutation',run_id:run,elapsed_ms:Math.round(performance.now()-started),error_kind:controller.signal.aborted?'cancelled':'save_unavailable'}));if(token===epoch.current&&e instanceof SavedRouteFailure&&[401,403,404].includes(e.status)){session.clear('Route save hidden because current access could not be verified.','authority_unavailable');return;}if(token===epoch.current)setMessage(controller.signal.aborted?'Save interrupted. Retry the same save to recover its result.':(e as Error).message);}
  finally{clearTimeout(timer);if(token===epoch.current)setBusy(false);}
 }
 const discard=pending.current&&<button disabled={busy} onClick={()=>{epoch.current++;work.current?.abort();pending.current=null;owner.current=null;setName('');setRetry(false);setSaved(false);setBusy(false);setHidden(true);setMessage('Retained route save discarded from this tab. Its server outcome remains unknown. Check access before starting again.');console.info(JSON.stringify({operation:'route_save',stage:'discard_pending',run_id:crypto.randomUUID(),elapsed_ms:0,error_kind:'outcome_unknown'}));}}>Discard uncertain route save</button>;
 if(!set.save_selection)return <p>Saving is unavailable for this calculation.</p>;
 if(hidden)return <section aria-label="Save selected route"><p role="status" aria-label="Selected route save status">{message}</p><button disabled={!session.getSnapshot().session?.authenticated} onClick={()=>void reopen()}>Check route save access</button>{discard}</section>;
 return <section aria-label="Save selected route"><label>Route name<input aria-label="New saved route name" maxLength={256} value={name} disabled={busy||retry||saved||!session.getSnapshot().session?.authenticated} onChange={e=>{owner.current=session.getSnapshot().session?.subject??null;setName(e.target.value);}}/></label><button disabled={busy||saved||!name.trim()||!session.getSnapshot().session?.authenticated} onClick={()=>void save()}>{retry?'Retry selected route save':'Save selected route'}</button><button disabled={!busy} onClick={()=>{epoch.current++;work.current?.abort();setBusy(false);setMessage('Save interrupted. Retry the same save to recover its result.');}}>Cancel selected route save</button>{discard}<p role="status" aria-label="Selected route save status">{message}</p></section>;
}
