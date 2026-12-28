import {useEffect,useRef,useState} from 'react';
import {usePrivateScope,useSession} from '../Session';
import {areaRequest,savedSnapshot} from '../areas/saved';
import {boundaryMatches,boundaryPoint,type BoundaryPoint,type BoundaryMatches} from './private-boundaries';
import {anySignal} from '../signals';

const NAMED=5,WAITING='Checking permitted custom areas…';
type Item=BoundaryMatches['items'][number];
const keyOf=(item:Item)=>item.id+':'+item.revision;
async function nameOf(item:Item,signal:AbortSignal):Promise<[string,string]>{
 const value=await savedSnapshot(await areaRequest('/'+item.id,signal));
 if(value.id!==item.id||value.revision!==item.revision||value.lifecycle!=='active')throw Error('Boundary selection changed.');
 return [keyOf(item),value.document.name];
}

/** The account's saved areas that hold this point. Nothing is shown or asked for while signed out. */
export function PrivateBoundaryLookup({point,sequence=0}:{point:BoundaryPoint;sequence?:number}){
 const {session}=useSession(),signedIn=!!session?.authenticated;
 const [page,setPage]=useState<BoundaryMatches|null>(null),[names,setNames]=useState<Record<string,string>>({}),[busy,setBusy]=useState(false),[message,setMessage]=useState(WAITING);
 const epoch=useRef(0),work=useRef<AbortController|null>(null),shown=useRef<{point:BoundaryPoint;after?:string}|null>(null),known=useRef(names);known.current=names;
 function clear(text:string){epoch.current++;work.current?.abort();shown.current=null;known.current={};setPage(null);setNames({});setBusy(false);setMessage(text);}
 const controller=usePrivateScope({clear:()=>clear('Private boundary matches cleared after access changed.'),validate:async signal=>{
  const current=shown.current,token=epoch.current;if(!current)return;
  try{const value=await boundaryMatches(current.point,current.after,signal);if(token!==epoch.current||shown.current!==current||signal.aborted)return;
   // A name stays only while the same revision is still permitted here.
   const kept=Object.fromEntries(value.items.flatMap(item=>{const name=known.current[keyOf(item)];return name===undefined?[]:[[keyOf(item),name]];}));
   setPage(value);setNames(kept);
  }catch{if(token===epoch.current&&shown.current===current)throw Error('Boundary access unavailable');}
 }},'private_boundaries');
 const report=(stage:string,started:number,abort:AbortController)=>console.info(JSON.stringify({operation:'private_boundary_lookup',stage,run_id:crypto.randomUUID(),elapsed_ms:Math.round(performance.now()-started),error_kind:abort.signal.aborted?'cancelled':'access_unavailable'}));
 /** Loads the names of these matches, all or none. */
 async function name(items:Item[],token:number,abort:AbortController){
  if(!items.length)return;
  const started=performance.now();setBusy(true);
  try{const found=await controller.privateRead(signal=>{const both=anySignal([signal,abort.signal]);return Promise.all(items.map(item=>nameOf(item,both)));});
   if(token===epoch.current&&!abort.signal.aborted)setNames(old=>({...old,...Object.fromEntries(found)}));}
  catch{if(token===epoch.current)clear('Area details changed or access is unavailable. Refresh boundary matches.');report('inspect',started,abort);}
  finally{if(token===epoch.current)setBusy(false);}
 }
 async function load(after?:string){
  clear(WAITING);const p=boundaryPoint(point),token=++epoch.current,abort=new AbortController();work.current=abort;setBusy(true);const started=performance.now(),timer=setTimeout(()=>abort.abort(),3000);
  try{const value=await controller.privateRead(signal=>boundaryMatches(p,after,anySignal([signal,abort.signal])));if(token!==epoch.current||abort.signal.aborted)return;shown.current={point:p,after};setPage(value);setMessage(value.items.length?'Permitted custom-area matches. Overlapping areas are separate results; none is an authoritative address.':'No permitted custom areas in this page. This does not establish a unique address.');
   clearTimeout(timer);await name(value.items.slice(0,NAMED),token,abort);}
  catch{if(token===epoch.current){setMessage('Permitted custom areas are unavailable. Check access and retry.');}report('matches',started,abort);}
  finally{clearTimeout(timer);if(token===epoch.current)setBusy(false);}
 }
 // Leaving the card, another pin or another account ends the work.
 useEffect(()=>{clear(WAITING);if(signedIn)void load();return()=>{epoch.current++;work.current?.abort();};},[point[0],point[1],sequence,signedIn,session?.subject]);
 if(!signedIn)return null;
 return <section aria-label="Permitted boundary matches"><h3>Your areas here</h3><button disabled={busy} onClick={()=>void load()}>Check permitted boundaries</button><p role="status" aria-label="Boundary lookup status">{message}</p>{page&&<><ul aria-label="Permitted custom areas">{page.items.map(item=>{const found=names[keyOf(item)];return <li key={item.id}><span>{found??`Area ${item.id}`} · revision {item.revision}</span>{found===undefined&&<button disabled={busy} onClick={()=>void name([item],epoch.current,work.current!)}>Inspect area {item.id}</button>}</li>;})}</ul>{page.next_after&&<><p>More permitted matches may exist. This page is not the complete boundary answer.</p><button disabled={busy} onClick={()=>void load(page.next_after)}>Next boundary matches</button></>}{page.items.length>1&&<p aria-label="Boundary ambiguity">Multiple permitted boundary matches; no unique address is inferred.</p>}</>}</section>;
}
