import {useEffect,useRef,useState} from 'react';
import type {Map as MapGL,GeoJSONSource} from 'maplibre-gl';
import {catalog,clipped,clickedFraction,Failure,fraction,percent,request,roadPage,selection,snapshot,uuid,type Catalog,type Snapshot,type Span} from './client';
import './roads.css';
import {useMetadata} from '../metadata/useMetadata';
import {Inspector} from '../metadata/Inspector';
import {usePrivateScope} from '../Session';
import {discardsAccountWork,type PrivateClearReason} from '../session-controller';
import {readPrivateReference,dropUnavailableReference,rememberPrivateReference} from '../map/view-state';

type RoadOperation='roads'|'next'|'catalog'|'load'|'restore'|'preview'|'save'|'retry';

export function RoadPanel({map,onPointPick,onPrivateFocus}:{map:MapGL|null;onPointPick?:()=>void;onPrivateFocus?:()=>void}){
 const [open,setOpen]=useState(false),[roads,setRoads]=useState<ReturnType<typeof roadPage>>({items:[]}),[road,setRoad]=useState(''),[current,setCurrent]=useState<Catalog|null>(null),[edgeID,setEdge]=useState(''),[scope,setScope]=useState('interval'),[direction,setDirection]=useState('selected'),[from,setFrom]=useState('0'),[to,setTo]=useState('100'),[spans,setSpans]=useState<Span[]>([]),[value,setValue]=useState<Snapshot|null>(null),[reference,setReference]=useState(''),[message,setMessage]=useState('Choose a road from the current catalogue. Each selection keeps its direction and exact extent.'),[busy,setBusy]=useState(false),[uncertain,setUncertain]=useState(false);
 const epoch=useRef(0),controller=useRef<AbortController|null>(null),pending=useRef<{body:string;key:string;owner:string}|null>(null),running=useRef(false),fit=useRef(false),latest=useRef({open,value,current,roads});latest.current={open,value,current,roads};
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
   if(selected?.id){const checked=await snapshot(await request('sections/'+selected.id,signal),true);if(token===epoch.current&&latest.current.value===selected&&!signal.aborted&&(checked.id!==selected.id||checked.revision!==selected.revision))clearPrivate();}
   else if(loaded){const checked=catalog(await request('catalog/'+loaded.road_id,signal));if(token===epoch.current&&latest.current.current===loaded&&!signal.aborted&&(checked.road_id!==loaded.road_id||checked.catalog_sha256!==loaded.catalog_sha256||checked.graph_release!==loaded.graph_release||checked.profile_release!==loaded.profile_release))clearPrivate();}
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
    const saved=JSON.parse(op.body);
    await session.privateRead(async signal=>{const checked=catalog(await request('catalog/'+saved.selection.road_id,signal));if(checked.road_id!==saved.selection.road_id||checked.catalog_sha256!==saved.catalog_sha256||checked.graph_release!==saved.graph_release||checked.profile_release!==saved.profile_release)throw Error('Road catalogue changed');});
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
  const update=()=>{if(!map.isStyleLoaded())return;const v=latest.current.open?latest.current.value:null;const data:GeoJSON.FeatureCollection={type:'FeatureCollection',features:v?v.binding.bindings.map(b=>{const p=clipped(b.edge,b.from_ppm,b.to_ppm);return {type:'Feature',properties:{state:v.binding.state},geometry:p.length===1?{type:'Point',coordinates:p[0]}:{type:'LineString',coordinates:p}};}):[]};
   const s=map.getSource(source) as GeoJSONSource|undefined;if(s)s.setData(data);else{map.addSource(source,{type:'geojson',data});map.addLayer({id:source,type:'line',source,filter:['==',['geometry-type'],'LineString'],paint:{'line-color':'#c04d16','line-width':7}});map.addLayer({id:source+'-point',type:'circle',source,filter:['==',['geometry-type'],'Point'],paint:{'circle-color':'#c04d16','circle-radius':7,'circle-stroke-width':2,'circle-stroke-color':'#fff'}});}
   if(v&&fit.current){fit.current=false;const points=v.binding.bindings.flatMap(b=>clipped(b.edge,b.from_ppm,b.to_ppm));onPrivateFocus?.();map.fitBounds([[Math.min(...points.map(p=>p[0])),Math.min(...points.map(p=>p[1]))],[Math.max(...points.map(p=>p[0])),Math.max(...points.map(p=>p[1]))]],{padding:45,maxZoom:16,duration:0});}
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
   if(kind==='catalog'){const c=catalog(await request('catalog/'+road,abort.signal));if(c.road_id!==road)throw Error('Road identity mismatch.');if(active()&&!abort.signal.aborted){setCurrent(c);fitRoad.current=true;setPicking(false);setEdge(c.edges[0].edge_id);setFrom(c.edges[0].forward?'0':'100');setTo(c.edges[0].forward?'100':'0');setSpans([]);setValue(null);setMessage('Road loaded. Choose the extent and directed edges.');}return;}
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
    if(!current)throw Error('Load a road first.');const chosen=selection(current,spans,scope,direction);const body=JSON.stringify({graph_release:current.graph_release,profile_release:current.profile_release,catalog_sha256:current.catalog_sha256,selection:chosen});const v=await snapshot(await request('preview',abort.signal,body,undefined,session.mutationProof()));if(v.binding.catalog_sha256!==current.catalog_sha256||v.binding.graph_release!==current.graph_release||v.binding.profile_release!==current.profile_release||JSON.stringify(v.binding.selection)!==JSON.stringify(chosen))throw Error('Road preview identity mismatch.');if(active()&&!abort.signal.aborted){setValue(v);fit.current=true;setMessage(v.binding.state==='matched'?'Selection preview ready. Review its extent, then save.':'Selection requires review. It cannot be used as an approved binding.');}return;
   }
   if(kind==='save'){if(pending.current)throw Error('Retry the same pending save.');if(!value||!current||value.id)throw Error('Preview the draft first.');pending.current={body:JSON.stringify({graph_release:current.graph_release,profile_release:current.profile_release,catalog_sha256:current.catalog_sha256,selection:value.binding.selection}),key:crypto.randomUUID(),owner:owner!};}
   const op=pending.current;if(op&&op.owner!==owner){clearPrivate('authority_changed');return;}if(!op)throw Error('No pending save.');const receipt=await request('sections',abort.signal,op.body,op.key,session.mutationProof());if(!uuid.test(receipt.resource_id)||receipt.revision!==1||!uuid.test(receipt.event_id))throw Error('Invalid road acknowledgement.');const v=await snapshot(await request('sections/'+receipt.resource_id,abort.signal),true);if(v.id!==receipt.resource_id||v.revision!==1||JSON.stringify(v.binding.selection)!==JSON.stringify(JSON.parse(op.body).selection)||v.binding.graph_release!==JSON.parse(op.body).graph_release||v.binding.profile_release!==JSON.parse(op.body).profile_release||v.binding.catalog_sha256!==JSON.parse(op.body).catalog_sha256)throw Error('Saved selection differs from its acknowledgement.');if(active()&&!abort.signal.aborted){pending.current=null;setUncertain(false);setValue(v);setReference(v.id!);rememberPrivateReference('road',v.id!);setMessage('Saved private road section. Reference retained below.');}
  }catch(e){if(active()){
    console.info(JSON.stringify({operation:'road_section',stage:kind,run_id:runID,elapsed_ms:Math.max(0,Math.round(performance.now()-started)),error_kind:abort.signal.aborted?'cancelled':e instanceof Failure&&[401,403,404].includes(e.status)?'access_denied':'request_unavailable'}));
    if(e instanceof Failure&&[401,403,404].includes(e.status)){session.clear('Private road details hidden because current access could not be verified.','authority_unavailable');return;}
    if(restoring){
     if(!abort.signal.aborted)dropUnavailableReference('road');
     setMessage('Saved road could not be restored. Check access before reopening.');
     return;
    }
    if(e instanceof Failure&&e.status>=400&&e.status<500){pending.current=null;setUncertain(false);}
    if(pending.current){setUncertain(true);setMessage('Save outcome unknown. Retry the same save to check it safely.');}else setMessage((abort.signal.aborted?'Request cancelled or timed out.':e instanceof Error?e.message:'Road selection unavailable.')+' Draft retained.');}}
  finally{
   clearTimeout(timer);
   if(active()){
    controller.current=null;
    running.current=false;
    setBusy(false);
   }
  }
 }
 const metadataControls=useMetadata({area:value?.id&&value.binding.state==='matched'?{id:value.id,revision:value.revision!}:null,open,locked:busy||uncertain||!value?.id,kind:'road_section'});
 const disabled=busy||uncertain;
 const [picking,setPicking]=useState(false);
 const fitRoad=useRef(false);
 useEffect(()=>{
  if(!map||!open||!current)return;
  const selected=current.edges.find(e=>e.edge_id===edgeID);if(!selected)return;
  const source='loaded-road-feature',layer=source+'-line';
  const install=()=>{if(!map.isStyleLoaded()||!privateVisible.current)return;const data:GeoJSON.Feature={type:'Feature',properties:{edge_id:selected.edge_id,road_id:current.road_id,catalog_sha256:current.catalog_sha256},geometry:{type:'LineString',coordinates:selected.shape??selected.geometry}};const old=map.getSource(source) as GeoJSONSource|undefined;if(old)old.setData(data);else{map.addSource(source,{type:'geojson',data});map.addLayer({id:layer,type:'line',source,paint:{'line-color':'#166a98','line-width':12,'line-opacity':.8}},map.getLayer('road-section-selection')?'road-section-selection':undefined);}
   if(fitRoad.current){fitRoad.current=false;const p=selected.shape??selected.geometry;onPrivateFocus?.();map.fitBounds([[Math.min(...p.map(x=>x[0])),Math.min(...p.map(x=>x[1]))],[Math.max(...p.map(x=>x[0])),Math.max(...p.map(x=>x[1]))]],{padding:60,maxZoom:16,duration:0});}
  };
  const pick=(event:{point:{x:number;y:number};lngLat:{lng:number;lat:number}})=>{
   if(!picking||disabled||!map.getLayer(layer))return;const hits=map.queryRenderedFeatures([event.point.x,event.point.y],{layers:[layer]});
   if(!hits.some(f=>f.properties?.edge_id===selected.edge_id&&f.properties?.road_id===current.road_id&&f.properties?.catalog_sha256===current.catalog_sha256))return;
   const pickStarted=performance.now(),pickID=crypto.randomUUID();
   try{const n=clickedFraction(selected,[event.lngLat.lng,event.lngLat.lat]);edit(()=>{setScope('point');setSpans([{edge_id:selected.edge_id,from_ppm:n,to_ppm:n}]);setFrom(percent(n));setTo(percent(n));});setPicking(false);setMessage('Point selected on the loaded graph feature. Preview it before saving.');}catch(e){console.warn({operation:'road_point_pick',stage:'projection',request_id:pickID,elapsed_ms:Math.max(0,performance.now()-pickStarted),error_kind:'input_rejected'});setMessage((e as Error).message);}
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
 function add(){try{if(!current)throw Error('Load a road.');const span={edge_id:edgeID,from_ppm:fraction(from),to_ppm:scope==='point'?fraction(from):fraction(to)};const next=scope==='point'?[span]:[...spans,span];selection(current,next,scope,direction);edit(()=>setSpans(next));}catch(e){setMessage((e as Error).message);}}
 return <section className="road-panel" aria-label="Road sections"><h2>Select a road section.</h2><p>Choose a road explicitly, then keep a point, a partial interval, or its whole mapped extent.</p><button aria-expanded={open} disabled={busy||!session.getSnapshot().session?.authenticated} onClick={()=>{if(privateHidden){void reopen();return;}if(open)stop();setOpen(!open);}}>{open?'Close road selector':'Open road selector'}</button>
 {open&&!privateHidden&&<><fieldset disabled={disabled}><legend>Choose a road</legend><button onClick={()=>void run('roads')}>Refresh roads</button>{roads.next_after&&<button onClick={()=>void run('next')}>Next roads page</button>}<label>Road catalogue<select aria-label="Road catalogue" value={road} onChange={e=>edit(()=>{setRoad(e.target.value);setCurrent(null);setSpans([]);})}><option value="">Choose a road</option>{roads.items.map(r=><option key={r.id} value={r.id}>{r.label} · {r.id}</option>)}</select></label><button disabled={!road} onClick={()=>void run('catalog')}>Load road</button></fieldset>
 {current&&<fieldset disabled={disabled}><legend>Choose the extent</legend><button aria-pressed={picking} onClick={()=>{if(!picking)onPointPick?.();setPicking(!picking);setMessage(picking?'Map point picking cancelled.':'Click the blue loaded road feature. Road identity and level remain the ones you selected.');}}>{picking?'Cancel road point pick':'Pick point on loaded road'}</button><label>Road scope<select aria-label="Road scope" value={scope} onChange={e=>edit(()=>{setScope(e.target.value);setSpans([]);})}><option value="interval">Partial interval</option><option value="section">Ordered section</option><option value="point">Point on road</option><option value="whole_road">Whole mapped road</option></select></label><label>Road direction<select aria-label="Road direction" value={direction} onChange={e=>edit(()=>setDirection(e.target.value))}><option value="selected">Selected direction</option><option value="both">Both directions on these physical segments</option></select></label>
 {scope==='whole_road'?<button onClick={()=>{const seen=new Set<string>();const next=current.edges.filter(e=>{if(seen.has(e.segment_id))return false;seen.add(e.segment_id);return true;}).map(e=>({edge_id:e.edge_id,from_ppm:e.forward?0:1000000,to_ppm:e.forward?1000000:0}));edit(()=>setSpans(next));}}>Select whole mapped road</button>:<><label>Directed road edge<select aria-label="Directed road edge" value={edgeID} onChange={e=>edit(()=>{setEdge(e.target.value);const edge=current.edges.find(x=>x.edge_id===e.target.value)!;setFrom(edge.forward?'0':'100');setTo(edge.forward?'100':'0');})}>{current.edges.map(e=><option key={e.edge_id} value={e.edge_id}>{e.forward?'Forward':'Reverse'} · {e.carriageway} · level {e.level} · {e.edge_id}</option>)}</select></label><div className="road-fractions"><label>{scope==='point'?'Point position (%)':'Interval start (%)'}<input aria-label="Road start percent" inputMode="decimal" value={from} maxLength={9} onChange={e=>edit(()=>setFrom(e.target.value))}/></label>{scope!=='point'&&<label>Interval end (%)<input aria-label="Road end percent" inputMode="decimal" value={to} maxLength={9} onChange={e=>edit(()=>setTo(e.target.value))}/></label>}</div><small>Positions follow the segment’s canonical geometry. Reverse edges run from higher to lower percentages.</small><button onClick={add}>{scope==='point'?'Select road point':'Add directed interval'}</button></>}
 <ol aria-label="Selected road intervals">{spans.map((s,i)=><li key={i}>{s.edge_id} · {percent(s.from_ppm)}% → {percent(s.to_ppm)}% <button aria-label={'Remove road interval '+(i+1)} onClick={()=>edit(()=>setSpans(spans.filter((_,n)=>n!==i)))}>Remove</button></li>)}</ol><button disabled={!spans.length} onClick={()=>void run('preview')}>Preview road selection</button></fieldset>}
 <button disabled={disabled||!value||!!value.id} onClick={()=>void run('save')}>Save road section</button><label>Saved section reference<input aria-label="Saved section reference" value={reference} maxLength={36} disabled={disabled} onChange={e=>edit(()=>setReference(e.target.value))}/></label><button disabled={disabled||!reference} onClick={()=>void run('load')}>Load saved section</button>
 {busy&&<button onClick={stop}>Cancel road request</button>}{uncertain&&<button disabled={busy} onClick={()=>void run('retry')}>Retry same road save</button>}
 {value&&<div aria-label="Road selection result"><strong>{value.binding.state==='matched'?'Explicit selection':'Review required'}</strong>{value.id&&<p>Private section {value.id} · revision {value.revision}</p>}<p>{value.binding.selection.scope.replace('_',' ')} · {value.binding.selection.direction==='both'?'both directions':'selected direction'}</p><p>The highlighted extent belongs only to this road’s physical segments and level.</p><details><summary>Selection identity and exact scope</summary><p>Graph {value.binding.graph_release} · profile {value.binding.profile_release}</p><pre aria-label="Road binding JSON">{value.document_json}</pre></details></div>}
 <Inspector target={value?.id&&value.binding.state==='matched'?`road-sections/${value.id}/${value.revision}`:null} locked={busy||uncertain} label="Selected road metadata" heading="Metadata on this road selection"/>
 {metadataControls}
 <button disabled={uncertain} onClick={()=>edit(()=>{setCurrent(null);setSpans([]);setReference('');setRoads({items:[]});setRoad('');})}>Clear road selection</button></>}
 {uncertain&&<button disabled={busy} onClick={()=>{clearPrivate();pending.current=null;setUncertain(false);setMessage('Uncertain road save discarded. Its server outcome remains unknown. Check access before starting a new selection.');}}>Discard uncertain road save</button>}
 <p role="status" aria-label="Road selection status">{message}</p></section>;
}
