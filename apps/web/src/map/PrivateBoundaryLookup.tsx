import {PrivateContentSearch} from './PrivateContentSearch';
import {useEffect,useRef,useState} from 'react';
import {usePrivateScope} from '../Session';
import {areaRequest,savedSnapshot,type SavedArea} from '../areas/saved';
import {boundaryMatches,boundaryPoint,type BoundaryPoint,type BoundaryMatches} from './private-boundaries';
import {SearchPanel} from './SearchPanel';
import {PostalPointLookup} from './PostalPointLookup';

// Product and isolated browser fixtures use this same point/epoch composition.
// Public release workspaces keep the protected consumer disabled until their
// actual identity-derived transport is mounted.
export function BoundarySearch({privateBoundaries=false,postalBoundaries=false,...props}:Parameters<typeof SearchPanel>[0]&{privateBoundaries?:boolean;postalBoundaries?:boolean}){
 const [lookup,setLookup]=useState<{point:BoundaryPoint|null;sequence:number}>({point:null,sequence:0});
 return <><SearchPanel {...props} onLookupPoint={privateBoundaries||postalBoundaries?point=>{setLookup(previous=>({point,sequence:previous.sequence+1}));props.onLookupPoint?.(point);}:props.onLookupPoint}/>
 {postalBoundaries&&lookup.point&&<PostalPointLookup key={lookup.sequence} point={lookup.point} release={props.release} onPIN={props.onPIN}/>}
 {privateBoundaries&&<><PrivateContentSearch/><PrivateBoundaryLookup point={lookup.point} sequence={lookup.sequence}/></>}</>;
}

export function PrivateBoundaryLookup({point,sequence=0}:{point:BoundaryPoint|null;sequence?:number}){
 const [page,setPage]=useState<BoundaryMatches|null>(null),[selected,setSelected]=useState<SavedArea|null>(null),[busy,setBusy]=useState(false),[message,setMessage]=useState('Choose an explicit coordinate or reverse lookup to check permitted custom areas.');
 const epoch=useRef(0),work=useRef<AbortController|null>(null),shown=useRef<{point:BoundaryPoint;after?:string}|null>(null),latest=useRef(point);latest.current=point;
 const selectedRef=useRef(selected);selectedRef.current=selected;
 function clear(text:string){epoch.current++;work.current?.abort();shown.current=null;selectedRef.current=null;setPage(null);setSelected(null);setBusy(false);setMessage(text);}
 const controller=usePrivateScope({clear:()=>clear('Private boundary matches cleared after access changed.'),validate:async signal=>{
  const current=shown.current,token=epoch.current;if(!current)return;
  try{const value=await boundaryMatches(current.point,current.after,signal);if(token!==epoch.current||shown.current!==current||signal.aborted)return;const selection=selectedRef.current;
   if(selection&&!value.items.some(item=>item.id===selection.id&&item.revision===selection.revision)){selectedRef.current=null;setSelected(null);}
   if(selection&&selectedRef.current===selection){const checked=await savedSnapshot(await areaRequest('/'+selection.id,signal));if(checked.id!==selection.id||checked.revision!==selection.revision)throw Error('Boundary selection changed.');}
   if(token===epoch.current&&shown.current===current&&!signal.aborted)setPage(value);
  }catch{if(token===epoch.current&&shown.current===current)throw Error('Boundary access unavailable');}
 }},'private_boundaries');
 async function load(after?:string){
  if(!point)return;clear('Checking permitted custom areas…');const p=boundaryPoint(point),token=++epoch.current,abort=new AbortController();work.current=abort;setBusy(true);const started=performance.now(),run=crypto.randomUUID(),timer=setTimeout(()=>abort.abort(),3000);
  try{const value=await controller.privateRead(signal=>boundaryMatches(p,after,AbortSignal.any([signal,abort.signal])));if(token!==epoch.current||abort.signal.aborted)return;shown.current={point:p,after};setPage(value);setMessage(value.items.length?'Permitted custom-area matches. Overlapping areas are separate results; none is an authoritative address.':'No permitted custom areas in this page. This does not establish a unique address.');}
  catch{if(token===epoch.current){setMessage('Permitted custom areas are unavailable. Check access and retry.');}console.info(JSON.stringify({operation:'private_boundary_lookup',stage:'matches',run_id:run,elapsed_ms:Math.round(performance.now()-started),error_kind:abort.signal.aborted?'cancelled':'access_unavailable'}));}
  finally{clearTimeout(timer);if(token===epoch.current)setBusy(false);}
 }
 async function inspect(id:string,revision:number){
  const token=++epoch.current,abort=new AbortController();work.current?.abort();work.current=abort;setBusy(true);setSelected(null);selectedRef.current=null;const started=performance.now(),run=crypto.randomUUID();
  try{const value=await controller.privateRead(async signal=>savedSnapshot(await areaRequest('/'+id,AbortSignal.any([signal,abort.signal]))));if(value.id!==id||value.revision!==revision||value.lifecycle!=='active')throw Error('Boundary selection changed.');if(token===epoch.current&&!abort.signal.aborted){setSelected(value);setMessage('Current permitted area details. Other boundary matches remain separate.');}}
  catch{if(token===epoch.current)clear('Area details changed or access is unavailable. Refresh boundary matches.');console.info(JSON.stringify({operation:'private_boundary_lookup',stage:'inspect',run_id:run,elapsed_ms:Math.round(performance.now()-started),error_kind:abort.signal.aborted?'cancelled':'access_unavailable'}));}
  finally{if(token===epoch.current)setBusy(false);}
 }
 useEffect(()=>{clear('Choose an explicit coordinate or reverse lookup to check permitted custom areas.');if(point&&controller.getSnapshot().session?.authenticated)void load();return()=>{epoch.current++;work.current?.abort();};},[point?.[0],point?.[1],sequence]);
 return <section aria-label="Permitted boundary matches"><h3>Custom areas at this point</h3><p>Boundary points may match several areas. Postal/place results and private custom areas have separate sources and permissions.</p><button disabled={!point||busy||!controller.getSnapshot().session?.authenticated} onClick={()=>void load()}>Check permitted boundaries</button><button disabled={!busy} onClick={()=>clear('Boundary lookup cancelled.')}>Cancel boundary lookup</button><button onClick={()=>clear('Boundary matches cleared.')}>Clear boundary matches</button><p role="status" aria-label="Boundary lookup status">{message}</p>{page&&<><ul aria-label="Permitted custom areas">{page.items.map(item=><li key={item.id}>Area {item.id} · revision {item.revision}<button disabled={busy} onClick={()=>void inspect(item.id,item.revision)}>Inspect area {item.id}</button></li>)}</ul>{page.next_after&&<><p>More permitted matches may exist. This page is not the complete boundary answer.</p><button disabled={busy} onClick={()=>void load(page.next_after)}>Next boundary matches</button></>}{page.items.length>1&&<p aria-label="Boundary ambiguity">Multiple permitted boundary matches; no unique address is inferred.</p>}</>}{selected&&<article aria-label="Selected permitted area"><h4>{selected.document.name}</h4><p>{selected.id} · revision {selected.revision}</p><p>Editor-entered area name; not a verified address.</p></article>}</section>;
}
