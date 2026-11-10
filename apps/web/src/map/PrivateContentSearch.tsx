import {useEffect,useRef,useState} from 'react';
import {usePrivateScope,useSession} from '../Session';
import {areaRequest,savedSnapshot,type SavedArea} from '../areas/saved';
import {resourceMatches,type ResourceMatches} from './private-boundaries';
export function PrivateContentSearch(){
 const {session}=useSession(),[query,setQuery]=useState(''),[page,setPage]=useState<ResourceMatches|null>(null),[selected,setSelected]=useState<SavedArea|null>(null),[message,setMessage]=useState('Search names of saved areas you can read.'),[busy,setBusy]=useState(false);
 const epoch=useRef(0),work=useRef<AbortController|null>(null),shown=useRef<{query:string;cursor?:string}|null>(null),current=useRef(selected);current.current=selected;
 function reset(text:string,eraseQuery=false){epoch.current++;work.current?.abort();shown.current=null;current.current=null;setSelected(null);setPage(null);setBusy(false);setMessage(text);if(eraseQuery)setQuery('');}
 const controller=usePrivateScope({clear:()=>reset('Private search cleared after access changed.',true),validate:async signal=>{
  const ref=shown.current,token=epoch.current;if(!ref)return;
  const value=await resourceMatches(ref.query,ref.cursor,signal);if(token!==epoch.current||signal.aborted)return;
  const selection=current.current;
  if(selection&&!value.items.some(item=>item.id===selection.id&&item.revision===selection.revision)){current.current=null;setSelected(null);}
  if(selection&&current.current===selection){const checked=await savedSnapshot(await areaRequest('/'+selection.id,signal));if(checked.revision!==selection.revision||checked.lifecycle!=='active')throw Error('Private search selection changed');}
  if(token===epoch.current&&!signal.aborted)setPage(value);
 }},'private_boundaries');
 useEffect(()=>{const changed=()=>reset('Saved areas changed. Search again.');window.addEventListener('maps-private-areas-changed',changed);return()=>{epoch.current++;work.current?.abort();window.removeEventListener('maps-private-areas-changed',changed);};},[]);
 async function search(cursor?:string){
  const text=query;reset('Searching permitted saved areas…');const token=epoch.current,abort=new AbortController(),started=performance.now(),runID=crypto.randomUUID();work.current=abort;setBusy(true);
  try{const result=await controller.privateRead(signal=>resourceMatches(text,cursor,AbortSignal.any([signal,abort.signal])));if(token!==epoch.current||abort.signal.aborted)return;shown.current={query:text,cursor};setPage(result);setMessage(result.items.length?'Current permitted saved-area names.':'No permitted matches on this page.');}
  catch(error){if(token===epoch.current&&!abort.signal.aborted){setMessage('Private search unavailable. Check access and try again.');console.info(JSON.stringify({operation:'private_content_search',stage:'search',run_id:runID,elapsed_ms:Math.round(performance.now()-started),error_kind:'access_unavailable'}));}}
  finally{if(token===epoch.current)setBusy(false);}
 }
 async function inspect(id:string,revision:number){
  epoch.current++;work.current?.abort();const token=epoch.current,abort=new AbortController(),started=performance.now(),runID=crypto.randomUUID();work.current=abort;setBusy(true);setSelected(null);current.current=null;
  try{const value=await controller.privateRead(async signal=>savedSnapshot(await areaRequest('/'+id,AbortSignal.any([signal,abort.signal]))));if(value.revision!==revision||value.lifecycle!=='active')throw Error('Saved area changed. Search again.');if(token===epoch.current&&!abort.signal.aborted){setSelected(value);setMessage('Current saved-area details.');}}
  catch(error){if(token===epoch.current&&!abort.signal.aborted){reset('Private area changed or access is unavailable. Search again.');console.info(JSON.stringify({operation:'private_content_search',stage:'inspect',run_id:runID,elapsed_ms:Math.round(performance.now()-started),error_kind:'access_unavailable'}));}}
  finally{if(token===epoch.current)setBusy(false);}
 }
 return <section aria-label="Private content search"><h3>Find saved areas</h3><form onSubmit={event=>{event.preventDefault();void search();}}><label>Saved area name<input aria-label="Private saved area name" value={query} maxLength={128} onChange={event=>{reset('Search changed. Submit to check current matches.');setQuery(event.target.value);}}/></label><button disabled={busy||!session?.authenticated}>Search my areas</button></form><button disabled={!busy} onClick={()=>reset('Private search cancelled.')}>Cancel private search</button><p role="status" aria-label="Private search status">{message}</p>{page&&<><ul aria-label="Private search matches">{page.items.map(item=><li key={item.id}>{item.label} · revision {item.revision}<button disabled={busy} onClick={()=>void inspect(item.id,item.revision)}>Inspect saved area {item.id}</button></li>)}</ul>{page.next_cursor&&<button disabled={busy} onClick={()=>void search(page.next_cursor)}>Next private search page</button>}</>}{selected&&<article aria-label="Private search area details"><h4>{selected.document.name}</h4><p>Saved revision {selected.revision}. Editor-entered name; not a verified address.</p></article>}</section>;
}
