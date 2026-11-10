import {ResourceExport} from './ResourceExport';
import {usePrivateScope} from '../Session';
import type {PrivateClearReason} from '../session-controller';
import {useEffect,useRef,useState} from 'react';
import {readPrivateReference,rememberPrivateReference} from '../map/view-state';
import {useMetadata} from '../metadata/useMetadata';
import type {Map as MapGL,GeoJSONSource} from 'maplibre-gl';
import {areaRequest,publicSnapshot,savedSnapshot,savedPage,AreaFailure,type SavedArea,type SavedPage,type SaveOperation,type RepairConsent} from './saved';
import {StudioResources} from './resources';
import type {Result} from './model';

export function useSavedAreas({open,version,getDraft,getRepair,loadDraft,map,locked,onPrivateClear}:{onPrivateClear?:()=>void;open:boolean;locked:boolean;version:number;getDraft:()=>string;getRepair?:()=>RepairConsent|null;loadDraft:(value:Result)=>void;map:MapGL|null}){
 const [overlayStatus,setOverlayStatus]=useState('No saved area selected.');
 const [current,setCurrent]=useState<SavedArea|null>(null),[restored,setRestored]=useState<SavedArea|null>(null),[page,setPage]=useState<SavedPage>({items:[]}),[selected,setSelected]=useState(''),[message,setMessage]=useState('Refresh saved areas to check availability.'),[busy,setBusy]=useState(false),[uncertain,setUncertain]=useState(false),[compare,setCompare]=useState<SavedArea|null>(null);
 const pending=useRef<SaveOperation|null>(null),interaction=useRef(0),epoch=useRef(0),resources=useRef(new StudioResources()),latest=useRef({version,loadDraft,locked});latest.current={version,loadDraft,locked};
 const [publicPreview,setPublicPreview]=useState<string|null>(null);
 const head=useRef<SavedArea|null>(null),running=useRef(false);
 const overlayArea=current??restored;
 const liveArea=useRef(overlayArea);liveArea.current=overlayArea;
 const metadataControls=useMetadata({area:current,open,locked});
 const clearPrivate=useRef<((reason:PrivateClearReason)=>void)>(()=>{});clearPrivate.current=reason=>{interaction.current++;epoch.current++;resources.current.cancelRequest();running.current=false;pending.current=null;head.current=null;liveArea.current=null;try{(map?.getSource('saved-area') as GeoJSONSource|undefined)?.setData({type:'FeatureCollection',features:[]});}catch{/* Removed maps have no visible private source. */}setCurrent(null);setRestored(null);setPage({items:[]});setSelected('');setCompare(null);setPublicPreview(null);setBusy(false);setUncertain(false);if(reason!=='inactive')rememberPrivateReference('area',null);onPrivateClear?.();setMessage('Private saved areas cleared after access changed.');};
 const session=usePrivateScope({clear:reason=>clearPrivate.current(reason),validate:async signal=>{
  const selected=liveArea.current,token=interaction.current;if(!selected)return;
  try{const checked=await savedSnapshot(await areaRequest('/'+selected.id,signal));if(token===interaction.current&&liveArea.current===selected&&!signal.aborted&&(checked.id!==selected.id||checked.revision!==selected.revision||checked.lifecycle!==selected.lifecycle))clearPrivate.current('authority_changed');}
  catch{if(token===interaction.current&&liveArea.current===selected)throw Error('Saved area access unavailable');}
 }},'saved_area');
 function display(value:SavedArea){setPublicPreview(null);rememberPrivateReference('area',value.id);if(head.current?.id===value.id&&head.current.revision>value.revision)return;head.current=value;setRestored(null);setCurrent(value);setSelected(value.id);}
 function stop(){running.current=false;epoch.current++;resources.current.cancelRequest();setBusy(false);if(pending.current){setUncertain(true);setMessage('Save outcome unknown. Retry the same save to recover its committed result. Draft retained.');}}
 useEffect(()=>{const id=readPrivateReference('area');if(!id)return;const controller=new AbortController();const timer=setTimeout(()=>controller.abort(),6000);let disposed=false;const generation=interaction.current;
  void areaRequest('/'+id,controller.signal).then(savedSnapshot).then(value=>{if(!disposed&&generation===interaction.current&&!head.current){setRestored(value);setSelected(value.id);}}).catch(()=>{if(!disposed&&generation===interaction.current&&!head.current)rememberPrivateReference('area',null);if(!disposed&&generation===interaction.current&&!head.current)setOverlayStatus('Saved area could not be restored. Refresh saved areas to check access.');}).finally(()=>clearTimeout(timer));
  return()=>{disposed=true;controller.abort();clearTimeout(timer);};
 },[]);
 useEffect(()=>{if(!open)stop();return()=>{epoch.current++;resources.current.dispose();};},[open]);
 useEffect(()=>{
  if(!map||!overlayArea||overlayArea.lifecycle==='archived'){setOverlayStatus(overlayArea?.lifecycle==='archived'?'Saved area archived; no active overlay.':'No saved area selected.');return;}const id='saved-area';setOverlayStatus('Rendering saved area…');
  const render=()=>{if(!map.isStyleLoaded())return;const data:GeoJSON.FeatureCollection={type:'FeatureCollection',features:liveArea.current===overlayArea&&overlayArea?.lifecycle==='active'?[{type:'Feature',id:overlayArea.id,properties:{revision:overlayArea.revision},geometry:overlayArea.document.geometry}]:[]};const source=map.getSource(id) as GeoJSONSource|undefined;if(source)source.setData(data);else{map.addSource(id,{type:'geojson',data});map.addLayer({id:id+'-fill',source:id,type:'fill',paint:{'fill-color':'#1a8079','fill-opacity':.28}});map.addLayer({id:id+'-line',source:id,type:'line',paint:{'line-color':'#125a55','line-width':3}});}};
  const ensure=()=>{if(!map.isStyleLoaded())return;if(!map.getSource(id))render();const source=map.getSource(id) as GeoJSONSource|undefined;const data=source?.serialize().data;if(source?.loaded()&&typeof data==='object'&&data.type==='FeatureCollection'&&data.features.length===1&&data.features[0].id===overlayArea.id&&data.features[0].properties?.revision===overlayArea.revision&&map.getLayer(id+'-fill')&&map.getLayer(id+'-line'))setOverlayStatus('Saved area shown · revision '+overlayArea.revision+'.');};
  render();map.on('style.load',render);map.on('load',render);map.on('idle',ensure);return()=>{map.off('style.load',render);map.off('load',render);map.off('idle',ensure);if(map.getLayer(id+'-fill'))map.removeLayer(id+'-fill');if(map.getLayer(id+'-line'))map.removeLayer(id+'-line');if(map.getSource(id))map.removeSource(id);};
 },[map,overlayArea]);
 async function run(kind:'list'|'load'|'compare'|'save'|'retry'|'archive'|'restore'|'new'|'publish'|'withdraw'|'preview',more=false){
  if(running.current||locked)return;interaction.current++;running.current=true;const startedVersion=latest.current.version,token=++epoch.current,work=resources.current.request();setBusy(true);setMessage('Checking saved area…');
  try{
   if(kind==='list'){
    const after=more?page.next_after:undefined,value=savedPage(await areaRequest(after?'?after='+after:'',work.signal));if(token!==epoch.current)return;setPage(value);setMessage(value.items.length?'Choose an area to load. Loading replaces the current draft.':'No saved areas on this page.');return;
   }
   if(kind==='load'||kind==='compare'){
    if(!selected)throw Error('Choose a saved area first.');const value=await savedSnapshot(await areaRequest('/'+selected,work.signal));if(token!==epoch.current)return;
    if(kind==='compare'||startedVersion!==latest.current.version||latest.current.locked){setCompare(value);setMessage('Latest committed area shown below. Your draft is unchanged.');return;}
    display(value);latest.current.loadDraft(value);setCompare(null);setMessage('Loaded saved revision '+value.revision+'.');return;
   }
   if(kind==='preview'){if(!current)throw Error('Load an area first.');setPublicPreview(null);const value=await publicSnapshot(await areaRequest('/'+current.id+'/publication',work.signal),current.id,current.revision);if(token!==epoch.current)return;setPublicPreview(value.area.document_json+'\n'+value.metadata.items.map(item=>item.document_json).join('\n'));setMessage('Public representation checked for saved revision '+current.revision+'.');return;}
   let operation=pending.current;
   if(kind!=='retry'){
    if(operation)throw Error('Resolve the pending save before another operation.');
    if(kind==='save'||kind==='new'){const repair=getRepair?.(),path=kind==='new'||!current?'':'/'+current.id;operation={method:repair?'POST':path?'PUT':'POST',path:repair?path+'/repair':path,key:crypto.randomUUID(),etag:kind==='new'?undefined:current?.etag,body:repair?repair.before:getDraft(),version:latest.current.version,...(repair?{repairMatch:repair.preview}:{})};}
    else{if(!current)throw Error('Load an area first.');operation={method:'POST',path:'/'+current.id+'/'+kind,key:crypto.randomUUID(),etag:current.etag,body:'{}',version:latest.current.version};}
    pending.current=operation;
   }
   if(!operation)throw Error('No pending save.');
   const value=await savedSnapshot(await areaRequest(operation.path,work.signal,operation,session.mutationProof()));if(token!==epoch.current)return;window.dispatchEvent(new Event('maps-private-areas-changed'));
   if(value.committed_revision===undefined||value.operation_key!==operation.key||operation.etag&&(value.id!==operation.path.split('/')[1]||value.committed_revision!==Number(operation.etag.split(':').at(-1)!.slice(0,-1))+1))throw Error('Missing save acknowledgement.');
   pending.current=null;setUncertain(false);display(value);setCompare(null);
   if((operation.method==='PUT'||operation.path===''||operation.repairMatch!==undefined)&&operation.version===latest.current.version&&!latest.current.locked)latest.current.loadDraft(value);
   setMessage('Saved revision '+value.committed_revision+'.'+(operation.version!==latest.current.version||latest.current.locked?' Current draft retained.':''));
  }catch(e){if(token===epoch.current){
   // Validation/precondition rejection proves no new mutation. A denied
   // post-commit read may hide an existing commit: retain its retry identity.
   if(kind!=='preview'&&e instanceof AreaFailure&&e.status>=400&&e.status<500){if(![401,403,404].includes(e.status)){pending.current=null;setUncertain(false);}if(e.status===401||e.status===403||e.status===404){rememberPrivateReference('area',null);head.current=null;setRestored(null);setCurrent(null);setPage({items:[]});setCompare(null);}}
   if(pending.current){setUncertain(true);setMessage('Save outcome unknown. Retry the same save. Draft retained. '+String(e));}else setMessage(String(e)+' · Draft retained.');
  }}finally{work.finish();if(token===epoch.current){running.current=false;setBusy(false);}}
 }
 return {overlayStatus,controls:<section aria-label="Saved areas"><h3>Saved areas</h3><p>Loading or reloading replaces the current draft. Saves use canonical server validation.</p><p>{current?'Save updates the loaded area. Save as new creates a separate area.':'Save creates a new area. Load an existing area to update it.'}</p>
  <button disabled={locked||busy||uncertain} onClick={()=>void run('list')}>Refresh saved areas</button><label>Saved area<select aria-label="Saved area" disabled={locked||busy||uncertain} value={selected} onChange={e=>{interaction.current++;epoch.current++;resources.current.cancelRequest();setBusy(false);setSelected(e.target.value);setCompare(null);setPublicPreview(null);}}><option value="">Choose an area</option>{[...page.items,...(overlayArea&&!page.items.some(i=>i.id===overlayArea.id)?[overlayArea]:[])].map(i=><option key={i.id} value={i.id}>{i.id} · revision {i.revision}</option>)}</select></label>
  {page.next_after&&<button disabled={locked||busy||uncertain} onClick={()=>void run('list',true)}>Next saved page</button>}
  <div className="area-actions"><button disabled={locked||busy||uncertain||!selected} onClick={()=>void run('load')}>Load selected area</button><button disabled={locked||busy||uncertain||!selected} onClick={()=>void run('compare')}>Compare latest area</button><button disabled={locked||busy||uncertain||current?.lifecycle==='archived'} onClick={()=>void run('save')}>Save area</button><button disabled={locked||busy||uncertain} onClick={()=>void run('new')}>Save as new area</button>{current&&<button disabled={locked||busy||uncertain} onClick={()=>void run(current.lifecycle==='archived'?'restore':'archive')}>{current.lifecycle==='archived'?'Restore saved area':'Archive saved area'}</button>}{busy&&<button onClick={stop}>Cancel saved request</button>}{uncertain&&<button disabled={locked||busy} onClick={()=>void run('retry')}>Retry same save</button>}</div>
  {current?.publication&&<div><p>Publication shares the entire saved area document. Keep private details in separate metadata records. Unsaved edits are retained.</p><p aria-label="Area publication state">{current.publication}</p><button disabled={locked||busy||uncertain||current.lifecycle!=='active'} onClick={()=>void run(current.publication==='published'?'withdraw':'publish')}>{current.publication==='published'?'Withdraw saved area':'Publish saved area'}</button><button disabled={locked||busy||uncertain||current.publication!=='published'} onClick={()=>void run('preview')}>Preview published area</button></div>}
  {publicPreview&&<pre aria-label="Public area preview">{publicPreview}</pre>}
  <p role="status" aria-label="Persistence status">{message}</p>{current&&<p aria-label="Saved area revision">{current.id} · revision {current.revision} · {current.lifecycle} · {current.document.name}</p>}
  {compare&&<div aria-label="Latest area comparison"><p>Committed revision {compare.revision}. Draft remains unchanged until you load it.</p><pre>{compare.document_json}</pre></div>}
 {current?.repair&&<p aria-label="Saved repair provenance">{current.repair.reason} Revision {current.repair.revision}.</p>}
 {current?.lifecycle==='active'&&<ResourceExport id={current.id} revision={current.revision}/>}
 {metadataControls}</section>};
}
