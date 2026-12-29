import {useEffect,useRef,useState} from 'react';
import type {Map as MapGL,GeoJSONSource} from 'maplibre-gl';
import {catalog,clickedFraction,request,roadPage,selection,snapshot,uuid,type Catalog,type Edge,type Snapshot,type Span} from './client';
import {bounds,checkPreview,checkReceipt,checkSavable,checkSaved,edgeFeature,edgeRange,failureMessage,failureOf,hitsEdge,metadataSubject,pinnedBy,pointSpan,previewMessage,sameCatalog,sameSection,sectionFeatures,sectionPoints,selectionBody,wholeRoad,withSpan,type PendingSave} from './road-rules';
import {ROAD_PROMPT} from './RoadShell';
import {useMetadata} from '../metadata/useMetadata';
import {usePrivateScope} from '../Session';
import {discardsAccountWork,type PrivateClearReason} from '../session-controller';
import {readPrivateReference,dropUnavailableReference,rememberPrivateReference} from '../map/view-state';

type RoadOperation='roads'|'next'|'catalog'|'load'|'restore'|'preview'|'save'|'retry';

export type RoadPanelProps={map:MapGL|null;onPointPick?:()=>void;onPrivateFocus?:()=>void};
/** The panel's state, effects and actions. RoadPanel draws them; road-rules decides. */
export function useRoadPanel({map,onPointPick,onPrivateFocus}:RoadPanelProps){
 const [open,setOpen]=useState(false),[roads,setRoads]=useState<ReturnType<typeof roadPage>>({items:[]}),[road,setRoad]=useState(''),[current,setCurrent]=useState<Catalog|null>(null),[edgeID,setEdge]=useState(''),[scope,setScope]=useState('interval'),[direction,setDirection]=useState('selected'),[from,setFrom]=useState('0'),[to,setTo]=useState('100'),[spans,setSpans]=useState<Span[]>([]),[value,setValue]=useState<Snapshot|null>(null),[reference,setReference]=useState(''),[message,setMessage]=useState(ROAD_PROMPT),[busy,setBusy]=useState(false),[uncertain,setUncertain]=useState(false);
 const epoch=useRef(0),controller=useRef<AbortController|null>(null),pending=useRef<PendingSave|null>(null),running=useRef(false),fit=useRef(false),latest=useRef({open,value,current,roads});latest.current={open,value,current,roads};
 const [privateHidden,setPrivateHidden]=useState(false);
 const roadPagePath=useRef('catalog');
 const restoreAttempted=useRef(false);
 const privateVisible=useRef(open);privateVisible.current=open&&!privateHidden;
 function clearPrivate(reason:PrivateClearReason='authority_unavailable'){
  privateVisible.current=false;latest.current={open:false,value:null,current:null,roads:{items:[]}};epoch.current++;controller.current?.abort();if(discardsAccountWork(reason))pending.current=null;running.current=false;fit.current=false;
  if(reason!=='inactive')rememberPrivateReference('road',null);
  for(const source of ['road-section-selection','loaded-road-feature'])try{(map?.getSource(source) as GeoJSONSource|undefined)?.setData({type:'FeatureCollection',features:[]});}catch{/* Removed maps cannot show private sources. */}
  setPrivateHidden(true);setOpen(false);setPicking(false);setBusy(false);setUncertain(!!pending.current);setRoads({items:[]});setRoad('');setCurrent(null);setEdge('');setSpans([]);setValue(null);setReference('');setMessage('Private road section cleared after access changed.');
 }
 const session=usePrivateScope({clear:clearPrivate,validate:async signal=>{
  if(pending.current&&pending.current.owner!==session.getSnapshot().session?.subject){clearPrivate('authority_changed');return;}
  const selected=latest.current.value,loaded=latest.current.current,token=epoch.current;
  try{
   if(selected?.id){const checked=await snapshot(await request('sections/'+selected.id,signal),true);if(token===epoch.current&&latest.current.value===selected&&!signal.aborted&&!sameSection(checked,selected))clearPrivate();}
   else if(loaded){const checked=catalog(await request('catalog/'+loaded.road_id,signal));if(token===epoch.current&&latest.current.current===loaded&&!signal.aborted&&!sameCatalog(checked,loaded))clearPrivate();}
   else if(latest.current.open&&latest.current.roads.items.length){const before=latest.current.roads,checked=roadPage(await request(roadPagePath.current,signal));if(token===epoch.current&&latest.current.roads===before&&!signal.aborted&&JSON.stringify(checked)!==JSON.stringify(before))clearPrivate();}
  }catch{if(token===epoch.current&&(latest.current.value===selected||latest.current.current===loaded))throw Error('Road section access unavailable');}
 }},'road_section');
 async function reopen(){
  const token=++epoch.current,started=performance.now(),run=crypto.randomUUID();setBusy(true);
  try{
   await session.refresh();const state=session.getSnapshot();if(token!==epoch.current)return;
   if(!state.session?.authenticated||state.message)throw Error('Road authority unavailable');
   const op=pending.current;
   if(op){
    if(op.owner!==state.session.subject){clearPrivate('authority_changed');return;}
    const pinned=pinnedBy(op.body);
    await session.privateRead(async signal=>{const checked=catalog(await request('catalog/'+pinned.road_id,signal));if(!sameCatalog(checked,pinned))throw Error('Road catalogue changed');});
   }
   if(token!==epoch.current||session.getSnapshot().session?.subject!==state.session.subject)return;
   setPrivateHidden(false);setOpen(true);setMessage(op?'Access checked. Retry the same uncertain road save to recover its result.':'Access checked. Choose a road or load a saved section.');
  }catch{console.info(JSON.stringify({operation:'road_section',stage:'reopen',run_id:run,elapsed_ms:Math.max(0,Math.round(performance.now()-started)),error_kind:'access_unavailable'}));if(token===epoch.current)setMessage('Road access could not be verified. Private fields remain hidden.');}
  finally{if(token===epoch.current)setBusy(false);}
 }
 function stop(){setPicking(false);epoch.current++;controller.current?.abort();running.current=false;setBusy(false);setMessage('Road request cancelled. Draft retained.');if(pending.current){setUncertain(true);setMessage('Save outcome unknown. Retry the same save to check it safely.');}}
 function clear(){
  setValue(null);
  rememberPrivateReference('road',null);
 }
 function edit(f:()=>void){stop();clear();f();setMessage('Selection changed. Preview it before saving.');}
 useEffect(()=>()=>{epoch.current++;controller.current?.abort();},[]);
 useEffect(()=>{if(!map)return;const source='road-section-selection';
  const update=()=>{if(!map.isStyleLoaded())return;const v=latest.current.open?latest.current.value:null;const data=sectionFeatures(v);
   const s=map.getSource(source) as GeoJSONSource|undefined;if(s)s.setData(data);else{map.addSource(source,{type:'geojson',data});map.addLayer({id:source,type:'line',source,filter:['==',['geometry-type'],'LineString'],paint:{'line-color':'#c04d16','line-width':7}});map.addLayer({id:source+'-point',type:'circle',source,filter:['==',['geometry-type'],'Point'],paint:{'circle-color':'#c04d16','circle-radius':7,'circle-stroke-width':2,'circle-stroke-color':'#fff'}});}
   if(v&&fit.current){fit.current=false;const points=sectionPoints(v);onPrivateFocus?.();map.fitBounds(bounds(points),{padding:45,maxZoom:16,duration:0});}
  };const ensure=()=>{if(map.isStyleLoaded()&&!map.getSource(source))update();};update();map.on('style.load',update);map.on('idle',ensure);return()=>{map.off('style.load',update);map.off('idle',ensure);for(const id of [source+'-point',source])if(map.getLayer(id))map.removeLayer(id);if(map.getSource(source))map.removeSource(source);};
 },[map,value,open]);
 async function run(kind:RoadOperation,requestedReference=reference){
  const {session:actor,generation}=session.getSnapshot();
  if(running.current||privateHidden||!actor?.authenticated)return;
  const restoring=kind==='restore';
  if(restoring)setOpen(true);
  if(['roads','next','catalog','preview','load'].includes(kind))clear();
  const token=++epoch.current,abort=new AbortController();
  controller.current=abort;
  running.current=true;
  setBusy(true);
  setMessage('Checking road selection…');
  const timer=setTimeout(()=>abort.abort(),6000);
  const owner=actor.subject,started=performance.now(),runID=crypto.randomUUID();
  const active=()=>{
   const current=session.getSnapshot();
   return token===epoch.current&&generation===current.generation&&owner===current.session?.subject;
  };
  try{
   if(kind==='roads'||kind==='next'){const pagePath='catalog'+(kind==='next'?'?after='+roads.next_after:'');const page=roadPage(await request(pagePath,abort.signal));if(active()&&!abort.signal.aborted){roadPagePath.current=pagePath;setRoads(page);setRoad('');setCurrent(null);setSpans([]);setValue(null);setMessage(page.items.length?'Choose a road. Its identity determines grouping.':'No accessible roads in the current catalogue.');}return;}
   if(kind==='catalog'){const c=catalog(await request('catalog/'+road,abort.signal));if(c.road_id!==road)throw Error('Road identity mismatch.');if(active()&&!abort.signal.aborted){setCurrent(c);fitRoad.current=true;setPicking(false);setEdge(c.edges[0].edge_id);range(c.edges[0]);setSpans([]);setValue(null);setMessage('Road loaded. Choose the extent and directed edges.');}return;}
   if(kind==='load'||restoring){
    if(!uuid.test(requestedReference))throw Error('Enter a saved section reference.');
    const saved=await snapshot(await request('sections/'+requestedReference,abort.signal),true);
    if(saved.id!==requestedReference)throw Error('Saved road identity mismatch.');
    if(active()&&!abort.signal.aborted){
     fit.current=true;
     setReference(requestedReference);
     setValue(saved);
     rememberPrivateReference('road',requestedReference);
     setMessage(restoring?'Saved section restored from reference. Access checked.':'Saved section loaded. Access checked for this read.');
    }
    return;
   }
   if(kind==='preview'){
    if(!current)throw Error('Load a road first.');const chosen=selection(current,spans,scope,direction);const body=selectionBody(current,chosen);const v=await snapshot(await request('preview',abort.signal,body,undefined,session.mutationProof()));checkPreview(v,current,chosen);if(active()&&!abort.signal.aborted){setValue(v);fit.current=true;setMessage(previewMessage(v));}return;
   }
   if(kind==='save'){if(pending.current)throw Error('Retry the same pending save.');checkSavable(value,current);pending.current={body:selectionBody(current!,value.binding.selection),key:crypto.randomUUID(),owner:owner!};}
   const op=pending.current;if(op&&op.owner!==owner){clearPrivate('authority_changed');return;}if(!op)throw Error('No pending save.');const receipt=await request('sections',abort.signal,op.body,op.key,session.mutationProof());checkReceipt(receipt);const v=await snapshot(await request('sections/'+receipt.resource_id,abort.signal),true);checkSaved(v,receipt.resource_id,op.body);if(active()&&!abort.signal.aborted){pending.current=null;setUncertain(false);setValue(v);setReference(v.id!);rememberPrivateReference('road',v.id!);setMessage('Saved private road section. Reference retained below.');}
  }catch(e){if(active()){
    const failure=failureOf(e,abort.signal.aborted);
    console.info(JSON.stringify({operation:'road_section',stage:kind,run_id:runID,elapsed_ms:Math.max(0,Math.round(performance.now()-started)),error_kind:failure.errorKind}));
    if(failure.denied){session.clear('Private road details hidden because current access could not be verified.','authority_unavailable');return;}
    if(restoring){
     if(!abort.signal.aborted)dropUnavailableReference('road');
     setMessage('Saved road could not be restored. Check access before reopening.');
     return;
    }
    if(failure.refused){pending.current=null;setUncertain(false);}
    if(pending.current)setUncertain(true);
    setMessage(failureMessage(e,abort.signal.aborted,!!pending.current));}}
  finally{
   clearTimeout(timer);
   if(active()){
    controller.current=null;
    running.current=false;
    setBusy(false);
   }
  }
 }
 const metadataControls=useMetadata({area:metadataSubject(value),open,locked:busy||uncertain||!value?.id,kind:'road_section'});
 const disabled=busy||uncertain;
 const [picking,setPicking]=useState(false);
 const fitRoad=useRef(false);
 useEffect(()=>{
  if(!map||!open||!current)return;
  const selected=current.edges.find(e=>e.edge_id===edgeID);if(!selected)return;
  const source='loaded-road-feature',layer=source+'-line';
  const install=()=>{if(!map.isStyleLoaded()||!privateVisible.current)return;const data=edgeFeature(selected,current);const old=map.getSource(source) as GeoJSONSource|undefined;if(old)old.setData(data);else{map.addSource(source,{type:'geojson',data});map.addLayer({id:layer,type:'line',source,paint:{'line-color':'#166a98','line-width':12,'line-opacity':.8}},map.getLayer('road-section-selection')?'road-section-selection':undefined);}
   if(fitRoad.current){fitRoad.current=false;const p=selected.shape??selected.geometry;onPrivateFocus?.();map.fitBounds(bounds(p),{padding:60,maxZoom:16,duration:0});}
  };
  const pick=(event:{point:{x:number;y:number};lngLat:{lng:number;lat:number}})=>{
   if(!picking||disabled||!map.getLayer(layer))return;const hits=map.queryRenderedFeatures([event.point.x,event.point.y],{layers:[layer]});
   if(!hitsEdge(hits,selected,current))return;
   const pickStarted=performance.now(),pickID=crypto.randomUUID();
   try{const n=clickedFraction(selected,[event.lngLat.lng,event.lngLat.lat]);const point=pointSpan(selected.edge_id,n);edit(()=>{setScope('point');setSpans(point.spans);setFrom(point.from);setTo(point.to);});setPicking(false);setMessage('Point selected on the loaded graph feature. Preview it before saving.');}catch(e){console.warn({operation:'road_point_pick',stage:'projection',request_id:pickID,elapsed_ms:Math.max(0,performance.now()-pickStarted),error_kind:'input_rejected'});setMessage((e as Error).message);}
  };
  const ensure=()=>{if(map.isStyleLoaded()&&!map.getSource(source))install();};
  const canvas=map.getCanvas(),cursor=canvas.style.cursor;if(picking&&!disabled)canvas.style.cursor='crosshair';
  install();map.on('style.load',install);map.on('idle',ensure);map.on('click',pick);
  return()=>{map.off('style.load',install);map.off('idle',ensure);map.off('click',pick);if(canvas.style.cursor==='crosshair')canvas.style.cursor=cursor;if(map.getLayer(layer))map.removeLayer(layer);if(map.getSource(source))map.removeSource(source);};
 },[map,open,current,edgeID,picking,disabled]);
 const authenticated=session.getSnapshot().session?.authenticated===true;
 useEffect(()=>{
  if(!authenticated||restoreAttempted.current)return;
  restoreAttempted.current=true;
  const saved=readPrivateReference('road');
  if(saved)void run('restore',saved);
 },[authenticated]);
 function add(){try{const next=withSpan(current,spans,{edge_id:edgeID,scope,direction,from,to});edit(()=>setSpans(next));}catch(e){setMessage((e as Error).message);}}
 function range(edge:Edge){const {from,to}=edgeRange(edge);setFrom(from);setTo(to);}
 // actions of the controls
 function toggle(){if(privateHidden){void reopen();return;}if(open)stop();setOpen(!open);}
 function chooseRoad(id:string){edit(()=>{setRoad(id);setCurrent(null);setSpans([]);});}
 function togglePick(){if(!picking)onPointPick?.();setPicking(!picking);setMessage(picking?'Map point picking cancelled.':'Click the blue loaded road feature. Road identity and level remain the ones you selected.');}
 function chooseScope(next:string){edit(()=>{setScope(next);setSpans([]);});}
 function chooseDirection(next:string){edit(()=>setDirection(next));}
 function selectWholeRoad(){const next=wholeRoad(current!.edges);edit(()=>setSpans(next));}
 function chooseEdge(id:string){edit(()=>{setEdge(id);range(current!.edges.find(x=>x.edge_id===id)!);});}
 function typeFrom(text:string){edit(()=>setFrom(text));}
 function typeTo(text:string){edit(()=>setTo(text));}
 function removeSpan(index:number){edit(()=>setSpans(spans.filter((_,n)=>n!==index)));}
 function typeReference(text:string){edit(()=>setReference(text));}
 function clearSelection(){edit(()=>{setCurrent(null);setSpans([]);setReference('');setRoads({items:[]});setRoad('');});}
 function discardUncertain(){clearPrivate();pending.current=null;setUncertain(false);setMessage('Uncertain road save discarded. Its server outcome remains unknown. Check access before starting a new selection.');}
 return {open,privateHidden,message,busy,uncertain,disabled,roads,road,current,edgeID,scope,direction,from,to,spans,value,reference,picking,authenticated,metadataControls,
  run,stop,add,toggle,chooseRoad,togglePick,chooseScope,chooseDirection,selectWholeRoad,chooseEdge,typeFrom,typeTo,removeSpan,typeReference,clearSelection,discardUncertain};
}
