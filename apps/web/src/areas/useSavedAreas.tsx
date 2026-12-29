import {usePrivateScope} from '../Session';
import {discardsAccountWork,type PrivateClearReason} from '../session-controller';
import {useEffect,useRef,useState} from 'react';
import {readPrivateReference,dropUnavailableReference,rememberPrivateReference} from '../map/view-state';
import {useMetadata} from '../metadata/useMetadata';
import type {Map as MapGL,GeoJSONSource} from 'maplibre-gl';
import {areaRequest,publicSnapshot,savedSnapshot,savedPage,savedAreaExport,type SavedArea,type SavedPage,type SaveOperation,type RepairConsent} from './saved';
import {StudioResources} from './resources';
import type {Result} from './model';
import {findSavedAreas,areaSearchQuery,sameAreaDiscovery,type AreaDiscovery} from './discovery';
import {SavedAreasView} from './SavedAreasView';
import {checkAcknowledged,failureMessage,failureOf,overlayData,overlayHolds,readErrorKind,replacesDraft,saveCommand,savedMessage,selectionChanged} from './saved-rules';
import {anySignal} from '../signals';

type Input={onPrivateClear?:(reason:PrivateClearReason)=>void;open:boolean;locked:boolean;version:number;getDraft:()=>string;getRepair?:()=>RepairConsent|null;loadDraft:(value:Result)=>void;map:MapGL|null};
export type SavedOperationKind='list'|'find'|'load'|'compare'|'save'|'retry'|'archive'|'restore'|'new'|'publish'|'withdraw'|'preview'|'export';
/** The panel's state and effects. SavedAreasView draws it; saved-rules decides. */
export function useSavedAreaState({open,version,getDraft,getRepair,loadDraft,map,locked,onPrivateClear}:Input){
 const [overlayStatus,setOverlayStatus]=useState('No saved area selected.');
 const [current,setCurrent]=useState<SavedArea|null>(null),[restored,setRestored]=useState<SavedArea|null>(null),[page,setPage]=useState<SavedPage>({items:[]}),[selected,setSelected]=useState(''),[message,setMessage]=useState('Refresh saved areas to check availability.'),[busy,setBusy]=useState(false),[uncertain,setUncertain]=useState(false),[compare,setCompare]=useState<SavedArea|null>(null);
 const pending=useRef<SaveOperation|null>(null),interaction=useRef(0),epoch=useRef(0),resources=useRef(new StudioResources()),latest=useRef({version,loadDraft,locked});latest.current={version,loadDraft,locked};
 const [privateHidden,setPrivateHidden]=useState(false),pendingOwner=useRef<string|null>(null);
 const [publicPreview,setPublicPreview]=useState<string|null>(null);
 const [search,setSearch]=useState(''),[searchNext,setSearchNext]=useState<string|undefined>();
 const listing=useRef<{kind:'list';after?:string;value:SavedPage}|{kind:'search';query:string;after?:string;value:AreaDiscovery}|null>(null);
 const head=useRef<SavedArea|null>(null),running=useRef(false);
 const overlayArea=current??restored;
 const liveArea=useRef(overlayArea);liveArea.current=overlayArea;
 const metadataControls=useMetadata({area:current,open,locked});
 const clearPrivate=useRef<((reason:PrivateClearReason)=>void)>(()=>{});clearPrivate.current=reason=>{
  interaction.current++;epoch.current++;resources.current.dispose();running.current=false;
  if(discardsAccountWork(reason)){pending.current=null;pendingOwner.current=null;}
  head.current=null;liveArea.current=null;listing.current=null;setSearch('');setSearchNext(undefined);
  try{(map?.getSource('saved-area') as GeoJSONSource|undefined)?.setData({type:'FeatureCollection',features:[]});}catch{/* Removed maps have no visible private source. */}
  setCurrent(null);setRestored(null);setPage({items:[]});setSelected('');setCompare(null);setPublicPreview(null);setBusy(false);setUncertain(!!pending.current);setPrivateHidden(true);
  if(reason!=='inactive')rememberPrivateReference('area',null);onPrivateClear?.(reason);setMessage('Private saved areas cleared after access changed. Check access before reopening.');
 };
 const sessionController=usePrivateScope({clear:reason=>clearPrivate.current(reason),validate:async signal=>{
  // Offline transitions can erase the prior session snapshot. The command's
  // retained owner must still be compared with the newly verified account.
  if(pending.current&&pendingOwner.current!==sessionController.getSnapshot().session?.subject){clearPrivate.current('authority_changed');return;}
  const selected=liveArea.current,listed=listing.current,token=interaction.current;
  try{
   await Promise.all([
    selected?(async()=>{const checked=await savedSnapshot(await areaRequest('/'+selected.id,signal));if(token===interaction.current&&liveArea.current===selected&&!signal.aborted&&selectionChanged(checked,selected))clearPrivate.current('authority_changed');})():Promise.resolve(),
    listed?(async()=>{if(listed.kind==='search'){const checked=await findSavedAreas(listed.query,listed.after,signal);if(token===interaction.current&&listing.current===listed&&!signal.aborted){if(!sameAreaDiscovery(checked,listed.value))clearPrivate.current('authority_unavailable');else{listing.current={...listed,value:checked};setSearchNext(checked.next_cursor);}}}else{const checked=savedPage(await areaRequest(listed.after?'?after='+listed.after:'',signal));if(token===interaction.current&&listing.current===listed&&!signal.aborted&&JSON.stringify(checked)!==JSON.stringify(listed.value))clearPrivate.current('authority_unavailable');}})():Promise.resolve(),
   ]);
  }catch{if(token===interaction.current&&(liveArea.current===selected||listing.current===listed))throw Error('Saved area access unavailable');}
 }},'saved_area');
 async function reopen(){
  const token=++epoch.current,started=performance.now(),run=crypto.randomUUID();let stage='session_refresh';setBusy(true);
  try{
   await sessionController.refresh();const state=sessionController.getSnapshot();
   if(token!==epoch.current||!state.session?.authenticated||state.message)throw Error('Saved area access unavailable');
   const command=pending.current,owner=pendingOwner.current;
   if(command){
    if(owner!==state.session.subject){clearPrivate.current('authority_changed');return;}
    const id=command.path.split('/')[1];
    stage='resource_read';if(id)await sessionController.privateRead(async signal=>{const checked=await savedSnapshot(await areaRequest('/'+id,signal));if(checked.id!==id)throw Error('Saved area identity mismatch');});
   }
   if(token!==epoch.current||sessionController.getSnapshot().session?.subject!==state.session.subject)return;
   setPrivateHidden(false);setMessage(command?'Access checked. Retry the same uncertain save to recover its result.':'Access checked. Refresh saved areas to continue.');
  }catch{console.info(JSON.stringify({operation:'saved_area',stage,run_id:run,elapsed_ms:Math.max(0,Math.round(performance.now()-started)),error_kind:'access_unavailable'}));if(token===epoch.current)setMessage('Saved area access could not be verified. Private fields remain hidden.');}
  finally{if(token===epoch.current)setBusy(false);}
 }

 function display(value:SavedArea){setPublicPreview(null);rememberPrivateReference('area',value.id);if(head.current?.id===value.id&&head.current.revision>value.revision)return;head.current=value;setRestored(null);setCurrent(value);setSelected(value.id);}
 function stop(){running.current=false;epoch.current++;resources.current.cancelRequest();setBusy(false);if(pending.current){setUncertain(true);setMessage('Save outcome unknown. Retry the same save to recover its committed result. Draft retained.');}}
 useEffect(()=>{const id=readPrivateReference('area');if(!id)return;const controller=new AbortController();const timer=setTimeout(()=>controller.abort(),6000);let disposed=false;const generation=interaction.current;
  void areaRequest('/'+id,controller.signal).then(savedSnapshot).then(value=>{if(value.id!==id)throw Error('Saved area identity mismatch');if(!disposed&&generation===interaction.current&&!head.current){setRestored(value);setSelected(value.id);}}).catch(()=>{if(!disposed&&generation===interaction.current&&!head.current)dropUnavailableReference('area');if(!disposed&&generation===interaction.current&&!head.current)setOverlayStatus('Saved area could not be restored. Refresh saved areas to check access.');}).finally(()=>clearTimeout(timer));
  return()=>{disposed=true;controller.abort();clearTimeout(timer);};
 },[]);
 useEffect(()=>{if(!open)stop();return()=>{epoch.current++;resources.current.dispose();};},[open]);
 useEffect(()=>{
  if(!map||!overlayArea||overlayArea.lifecycle==='archived'){setOverlayStatus(overlayArea?.lifecycle==='archived'?'Saved area archived; no active overlay.':'No saved area selected.');return;}const id='saved-area';setOverlayStatus('Rendering saved area…');
  const render=()=>{if(!map.isStyleLoaded())return;const data=overlayData(overlayArea,liveArea.current===overlayArea);const source=map.getSource(id) as GeoJSONSource|undefined;if(source)source.setData(data);else{map.addSource(id,{type:'geojson',data});map.addLayer({id:id+'-fill',source:id,type:'fill',paint:{'fill-color':'#1a8079','fill-opacity':.28}});map.addLayer({id:id+'-line',source:id,type:'line',paint:{'line-color':'#125a55','line-width':3}});}};
  const ensure=()=>{if(!map.isStyleLoaded())return;if(!map.getSource(id))render();const source=map.getSource(id) as GeoJSONSource|undefined;const data=source?.serialize().data;if(source?.loaded()&&overlayHolds(data,overlayArea)&&map.getLayer(id+'-fill')&&map.getLayer(id+'-line'))setOverlayStatus('Saved area shown · revision '+overlayArea.revision+'.');};
  render();map.on('style.load',render);map.on('load',render);map.on('idle',ensure);return()=>{map.off('style.load',render);map.off('load',render);map.off('idle',ensure);if(map.getLayer(id+'-fill'))map.removeLayer(id+'-fill');if(map.getLayer(id+'-line'))map.removeLayer(id+'-line');if(map.getSource(id))map.removeSource(id);};
 },[map,overlayArea]);
 async function run(kind:SavedOperationKind,more=false){
  if(privateHidden||running.current||locked)return;
  if(pending.current&&pendingOwner.current!==sessionController.getSnapshot().session?.subject){clearPrivate.current('authority_changed');return;}
  interaction.current++;running.current=true;const startedVersion=latest.current.version,token=++epoch.current,work=resources.current.request(),started=performance.now(),runID=crypto.randomUUID();let readAttempted=false;setBusy(true);setMessage('Checking saved area…');
  try{
   if(kind==='find'){
    const after=more?searchNext:undefined,query=search;areaSearchQuery(query,after);readAttempted=true;
    const value=await sessionController.privateRead(async signal=>{try{return await findSavedAreas(query,after,anySignal([signal,work.signal]));}catch(e){console.info(JSON.stringify({operation:'saved_area',stage:'discovery',run_id:runID,elapsed_ms:Math.max(0,Math.round(performance.now()-started)),error_kind:readErrorKind(e,signal.aborted||work.signal.aborted,'discovery_unavailable')}));throw e;}});
    if(token!==epoch.current||work.signal.aborted)return;listing.current={kind:'search',query,after,value};setPage({items:value.items});setSelected('');setSearchNext(value.next_cursor);setMessage(value.items.length?'Choose a matching saved area. Loading replaces the current draft.':'No matching saved areas on this page.');return;
   }
   if(kind==='export'){
    if(!current)throw Error('Load an area before downloading.');readAttempted=true;
    const selectedArea=current,raw=await sessionController.privateRead(async signal=>{try{return await savedAreaExport(selectedArea,anySignal([signal,work.signal]));}catch(e){console.info(JSON.stringify({operation:'saved_area',stage:'export',run_id:runID,elapsed_ms:Math.max(0,Math.round(performance.now()-started)),error_kind:readErrorKind(e,signal.aborted||work.signal.aborted,'export_unavailable')}));throw e;}});
    if(token!==epoch.current||work.signal.aborted||liveArea.current!==selectedArea)return;
    const url=resources.current.objectURL(new Blob([raw],{type:'application/json'})),link=document.createElement('a');link.href=url;link.download=`area-${selectedArea.id}-r${selectedArea.revision}.json`;
    try{link.click();}catch{resources.current.releaseURL(url);throw Error('Saved area download could not start.');}
    setMessage('Downloaded committed area revision '+selectedArea.revision+'. Unsaved edits remain in this tab.');return;
   }
   if(kind==='list'){
    readAttempted=true;const after=more?page.next_after:undefined,value=savedPage(await areaRequest(after?'?after='+after:'',work.signal));if(token!==epoch.current)return;listing.current={kind:'list',after,value};setPage(value);setSearch('');setSearchNext(undefined);setMessage(value.items.length?'Choose an area to load. Loading replaces the current draft.':'No saved areas on this page.');return;
   }
   if(kind==='load'||kind==='compare'){
    if(!selected)throw Error('Choose a saved area first.');readAttempted=true;const value=await savedSnapshot(await areaRequest('/'+selected,work.signal));if(value.id!==selected)throw Error('Saved area identity mismatch');if(token!==epoch.current)return;
    if(kind==='compare'||startedVersion!==latest.current.version||latest.current.locked){setCompare(value);setMessage('Latest committed area shown below. Your draft is unchanged.');return;}
    display(value);latest.current.loadDraft(value);setCompare(null);setMessage('Loaded saved revision '+value.revision+'.');return;
   }
   if(kind==='preview'){if(!current)throw Error('Load an area first.');setPublicPreview(null);const value=await publicSnapshot(await areaRequest('/'+current.id+'/publication',work.signal),current.id,current.revision);if(token!==epoch.current)return;setPublicPreview(value.area.document_json+'\n'+value.metadata.items.map(item=>item.document_json).join('\n'));setMessage('Public representation checked for saved revision '+current.revision+'.');return;}
   let operation=pending.current;
   if(kind!=='retry'){
    if(operation)throw Error('Resolve the pending save before another operation.');
    operation=saveCommand(kind,{current,getRepair,getDraft,version:latest.current.version});
    pendingOwner.current=sessionController.getSnapshot().session?.subject??null;
    if(!pendingOwner.current)throw Error('Sign in required to save an area.');pending.current=operation;
   }
   if(!operation)throw Error('No pending save.');
   const value=await savedSnapshot(await areaRequest(operation.path,work.signal,operation,sessionController.mutationProof()));if(token!==epoch.current)return;window.dispatchEvent(new Event('maps-private-areas-changed'));
   checkAcknowledged(value,operation);
   pending.current=null;pendingOwner.current=null;listing.current=null;setPage({items:[]});setSearchNext(undefined);setUncertain(false);display(value);setCompare(null);
   if(replacesDraft(operation,latest.current.version,latest.current.locked))latest.current.loadDraft(value);
   setMessage(savedMessage(operation,value.committed_revision,latest.current.version,latest.current.locked));
  }catch(e){if(token===epoch.current){
   const failure=failureOf(e,kind,readAttempted,work.signal.aborted);
   console.info(JSON.stringify({operation:'saved_area',stage:failure.stage,action:kind,run_id:runID,elapsed_ms:Math.max(0,Math.round(performance.now()-started)),error_kind:failure.errorKind}));
   if(failure.hides){
    // A denied post-commit read does not prove the write failed. Clear all
    // private representations, retaining only the hidden same-account command.
    sessionController.clear('Private saved areas cleared because current access could not be verified.','authority_unavailable');return;
   }
   if(failure.refused){pending.current=null;pendingOwner.current=null;setUncertain(false);}
   if(pending.current)setUncertain(true);
   setMessage(failureMessage(e,!!pending.current));
  }}finally{work.finish();if(token===epoch.current){running.current=false;setBusy(false);}}
 }
 function discardUncertain(){interaction.current++;epoch.current++;resources.current.cancelRequest();running.current=false;pending.current=null;pendingOwner.current=null;setBusy(false);setUncertain(false);setMessage('Retained area save discarded from this tab. Its server outcome remains unknown. Check access before starting again.');console.info(JSON.stringify({operation:'saved_area',stage:'discard_pending',run_id:crypto.randomUUID(),elapsed_ms:0,error_kind:'outcome_unknown'}));}
 function typeSearch(text:string){interaction.current++;epoch.current++;listing.current=null;setSearch(text);setSearchNext(undefined);setPage({items:[]});setSelected('');}
 function choose(id:string){interaction.current++;epoch.current++;resources.current.cancelRequest();setBusy(false);setSelected(id);setCompare(null);setPublicPreview(null);}
 return {overlayStatus,overlayArea,privateHidden,message,busy,uncertain,locked,current,page,selected,compare,publicPreview,search,searchNext,pending,sessionController,metadataControls,reopen,discardUncertain,typeSearch,choose,run,stop};
}
export function useSavedAreas(input:Input){
 const state=useSavedAreaState(input);
 return {overlayStatus:state.overlayStatus,controls:<SavedAreasView state={state}/>};
}
