import {useEffect,useRef,useState} from 'react';
import {checkSearchPage,discoveryRequest,type SearchPage} from './discovery';
import type {ReleaseClient} from './release';

/** Tile attributes are display data. Resolve details independently on this pin. */
export function CanonicalFeature({release,id}:{release:ReleaseClient;id:string}){
 const [page,setPage]=useState<SearchPage|null>(null),[message,setMessage]=useState('Source detail has not been loaded.'),[busy,setBusy]=useState(false);
 const current=useRef<AbortController|null>(null),generation=useRef(0);
 useEffect(()=>{generation.current++;current.current?.abort();setPage(null);setBusy(false);setMessage('Source detail has not been loaded.');return()=>{generation.current++;current.current?.abort();};},[id,release]);
 async function load(){
  current.current?.abort();const abort=new AbortController();current.current=abort;const token=++generation.current;
  setPage(null);setBusy(true);setMessage('Loading source geometry and attributes…');
  try{
   const result=checkSearchPage(await discoveryRequest<SearchPage>('features/'+id,new URLSearchParams({lang:'en'}),abort.signal,release));
   if(result.features.length!==1||result.features[0].id!==id)throw Error('Source detail does not match the selected feature.');
   if(token!==generation.current||abort.signal.aborted)return;
   setPage(result);setMessage('Source detail loaded from this map version.');
  }catch(error){if(token===generation.current&&!abort.signal.aborted)setMessage(error instanceof Error?error.message:'Source detail is unavailable for this feature.');}
  finally{if(token===generation.current)setBusy(false);}
 }
 const feature=page?.features[0];
 return <section aria-label="Canonical feature detail"><h3>Source feature</h3><button disabled={busy} onClick={()=>void load()}>Load source detail</button><p role="status" aria-label="Source feature status">{message}</p>{feature&&<><dl><dt>Source reference</dt><dd>{feature.id}</dd><dt>Source name</dt><dd>{feature.label.text}</dd><dt>Source release</dt><dd>{page!.release.release_id}</dd><dt>Source</dt><dd>{page!.release.source_id}</dd><dt>Geometry</dt><dd>{feature.geometry?.type??feature.geometry_status}</dd></dl><details><summary>Source geometry and attributes</summary><pre>{JSON.stringify(feature,null,2)}</pre></details></>}</section>;
}
