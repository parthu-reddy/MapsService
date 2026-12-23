import {useEffect,useLayoutEffect,useRef,useState,useMemo,type RefObject} from 'react';
import {Map as MapGL,NavigationControl,addProtocol,type GeoJSONSource,type RequestParameters,type TransformStyleFunction} from 'maplibre-gl';
import {TerraDraw,TerraDrawPolygonMode,TerraDrawSelectMode} from 'terra-draw';
import {TerraDrawMapLibreGLAdapter} from 'terra-draw-maplibre-gl-adapter';
import type {Feature,Polygon} from 'geojson';
import {useSession} from '../Session';
import type {PrivateClearReason} from '../session-controller';
import {mapsIdentity} from '../auth-lifecycle';
import {VerifiedAssets,loadVerified,readRelease} from '../map-assets/load';
import {AreaDocument,type AreaFeature} from './document';
import {editRingVertex,type VertexOperation} from './vertices';
import {canonicalExport,documentJSON,metadataJSON,editorRequest,IMPORT_BYTES,NAME_BYTES,fitsBytes,type AreaInput,type Result} from './model';
import './studio.css';
import {drawStyles} from './draw-styles';
import {approximateAreaM2} from './preview';
import {useSavedAreas} from './useSavedAreas';
import {observeMapResources} from '../map/resource-observer';
import type {RepairConsent} from './saved';
import {StudioResources,repairHistory as retainRepair,type RepairRecord} from './resources';
addProtocol('verified',loadVerified);
const preserve:TransformStyleFunction=(previous,next)=>{
 if(!previous)return next;
 const owns=(id:string)=>id.startsWith('area-draw-')||id==='area-canonical'||id==='area-repair';
 return {...next,sources:{...next.sources,...Object.fromEntries(Object.entries(previous.sources).filter(([id])=>owns(id)))},layers:[...next.layers,...previous.layers.filter(l=>'source'in l&&typeof l.source==='string'&&owns(l.source))]};
};
/** The studio behind LazyAreaStudio's button: `opener` is that button and `onOverlayStatus` fills its status line. */
export function AreaStudio({releaseURL,workspaceMap,shown,open,setOpen,opener,onOverlayStatus}:{/** False once another level or tool covers the Studio panel: a modal dialog must not stay open unseen. */shown:boolean;releaseURL:string;workspaceMap:MapGL|null;open:boolean;setOpen:(open:boolean)=>void;opener:RefObject<HTMLButtonElement|null>;onOverlayStatus:(text:string)=>void}){
 const {controller:session}=useSession();
 const [revision,setRevision]=useState(0),[message,setMessage]=useState('Create an area or import an explicit EPSG:4326 document. Drafts stay in this tab.'),[ready,setReady]=useState(false);
 const metadataRaw=useRef('{"attributes":{}}'),doc=useRef<AreaDocument|null>(null),metadata=useRef<Omit<AreaInput,'geometry'>>({name:'Untitled area',attributes:{}}),[name,setName]=useState('Untitled area');
 const [ring,setRing]=useState(''),[part,setPart]=useState(''),[vertex,setVertex]=useState(0),[lon,setLon]=useState(''),[lat,setLat]=useState('');
 const [drawing,setDrawing]=useState(false),[busy,setBusy]=useState(false),[result,setResult]=useState<Result|null>(null),[preview,setPreview]=useState<{kind:'import'|'repair';value:Result;revision:number}|null>(null),[importText,setImportText]=useState(''),[exportText,setExportText]=useState('');
 const dialog=useRef<HTMLDialogElement>(null),element=useRef<HTMLDivElement>(null),map=useRef<MapGL|null>(null),draw=useRef<TerraDraw|null>(null),loading=useRef(false),pending=useRef<{kind:'new'|'part'|'hole';part:string;revision:number}|null>(null),theme=useRef(false),assets=useRef('');
 const epoch=useRef(0),resources=useRef(new StudioResources()),localRevision=useRef(0),repairBefore=useRef<string|null>(null);
 const privateDraft=useRef(false);
 const acceptedRepair=useRef<RepairConsent|null>(null);
 const [repairHistory,setRepairHistory]=useState<RepairRecord[]>([]);
 const [mapRetry,setMapRetry]=useState(0),redrawPending=useRef(false);
 const state=doc.current?.value,draft=doc.current?.draft(),selected=draft?.editorFeatures.find(f=>f.id===ring),points=selected?.geometry.coordinates[0].slice(0,-1)??[];
 const approximate=useMemo(()=>doc.current?approximateAreaM2(doc.current.value.feature.geometry):null,[revision]);
 function invalidate(){epoch.current++;resources.current.cancelRequest();repairBefore.current=null;setBusy(false);setResult(null);setPreview(null);setExportText('');}
 function inputJSON():string{if(!doc.current)throw Error('Draw or import an area first.');return documentJSON(metadata.current.name,doc.current.value.feature.geometry,metadataRaw.current);}
 function overlay(m:MapGL,id:string,feature:AreaFeature|null,color:string){
  const data=feature??{type:'FeatureCollection' as const,features:[]};const source=m.getSource(id) as GeoJSONSource|undefined;
  if(source)source.setData(data);else{m.addSource(id,{type:'geojson',data});m.addLayer({id:id+'-fill',source:id,type:'fill',paint:{'fill-color':color,'fill-opacity':.25}});m.addLayer({id:id+'-line',source:id,type:'line',paint:{'line-color':color,'line-width':3}});}
 }
 function refresh(text?:string,changed=true){
  if(changed){invalidate();localRevision.current++;setRevision(localRevision.current);}
  // A ready renderer can temporarily be loading a style/source after a resize
  // or edit. Keep the latest draft pending until idle can safely reconcile it.
  redrawPending.current=true;
  const d=draw.current,m=map.current;if(d&&m?.isStyleLoaded()){
   loading.current=true;
   try{d.setMode('select');d.clear();if(doc.current){const added=d.addFeatures(doc.current.draft().editorFeatures);if(added.some(r=>!r.valid))setMessage('Some rings need coordinate-form editing. Exact draft retained.');}overlay(m,'area-canonical',doc.current?.value.feature??null,'#1a8079');if(changed)overlay(m,'area-repair',null,'#d66d21');redrawPending.current=false;}finally{loading.current=false;}
  }
  if(text)setMessage(text);
 }
 function action(run:()=>void,text:string){try{run();refresh(text);}catch(e){refresh('Edit refused: '+String(e),false);}}
 function finishDrawing(){pending.current=null;setDrawing(false);}
 function cancel(){finishDrawing();refresh('Drawing discarded; previous draft retained.',false);}
 function begin(kind:'new'|'part'|'hole'){
  if(!draw.current||!ready||pending.current)return;
  pending.current={kind,part,revision:doc.current?.value.revision??0};setDrawing(true);invalidate();draw.current.setMode('polygon');setMessage('Choose at least three vertices; close on the first vertex or press Enter. Escape discards drawing.');
 }
 useEffect(()=>{
  if(!open)return;dialog.current?.showModal();let disposed=false,m:MapGL|undefined,verified:VerifiedAssets|undefined,stopGraphics:(()=>void)|undefined,graphicsLost=false,restoring=false;const controller=new AbortController();setReady(false);finishDrawing();theme.current=document.documentElement.classList.contains('dark');
  const unavailable=()=>{if(!disposed)setMessage('Area map resource unavailable. Draft and coordinate controls are retained.');};
  void(async()=>{try{
   const release=await readRelease(new URL(releaseURL,location.href).href,controller.signal);if(disposed)return;const checked=verified=new VerifiedAssets(release,unavailable);assets.current=release.asset_url+'/styles/';
   const prefixes=[release.asset_url+'/',release.tilejson.slice(0,release.tilejson.lastIndexOf('/')+1)];
   m=new MapGL({container:element.current!,trackResize:true,style:assets.current+(theme.current?'dark':'streets')+'.json',center:[77.603,12.977],zoom:14,maxZoom:22,attributionControl:{compact:true},localIdeographFontFamily:false,transformRequest:raw=>{const u=new URL(raw,location.href);if(u.search||u.hash||u.username||!prefixes.some(p=>u.href.startsWith(p)))throw Error('Unapproved map resource');return {url:checked.owns(u.href)?checked.url(u.href):u.href,credentials:'omit'} as unknown as RequestParameters;}});
   observeMapResources(m,'editor');map.current=m;m.addControl(new NavigationControl());const current=m;
   m.getCanvas().setAttribute('aria-label','Interactive area map');
   // Stop the adapter before MapLibre's target-phase context-loss listener
   // removes its sources. Its queued animation-frame render then sees an
   // unregistered adapter instead of writing to destroyed sources.
   const pauseDrawing=()=>draw.current?.stop(),canvas=m.getCanvas();canvas.addEventListener('webglcontextlost',pauseDrawing,true);stopGraphics=()=>canvas.removeEventListener('webglcontextlost',pauseDrawing,true);
   m.on('load',()=>{
    if(disposed)return;
    const drawn=drawStyles(name=>getComputedStyle(document.documentElement).getPropertyValue(name));
    const editor=new TerraDraw({adapter:new TerraDrawMapLibreGLAdapter({map:current,coordinatePrecision:15,prefixId:'area-draw'}),modes:[new TerraDrawPolygonMode({styles:{fillOpacity:0,outlineWidth:2,...drawn.polygon}}),new TerraDrawSelectMode({styles:drawn.select,flags:{polygon:{feature:{draggable:true,coordinates:{draggable:true,midpoints:true,deletable:true}}}}})]});
    draw.current=editor;editor.start();refresh(undefined,false);setReady(true);
    editor.on('finish',(id,context)=>{
     if(loading.current)return;const operation=pending.current,captured=editor.getSnapshotFeature(id) as Feature<Polygon>|undefined;
     if(operation&&context.action==='draw')queueMicrotask(()=>{
      if(disposed||draw.current!==editor||operation!==pending.current)return;finishDrawing();action(()=>{if(!captured)throw Error('No completed ring');if(operation.kind==='new')doc.current=AreaDocument.create({...captured,id:crypto.randomUUID(),properties:{}});else if(operation.kind==='part')doc.current!.addPart(captured,operation.revision);else doc.current!.addHole(operation.part,captured,operation.revision);},'Drawing added to the draft. Validate topology and coverage before export.');
     });
     else if(!operation&&doc.current){const currentDoc=doc.current,expected=currentDoc.value.revision,ids=new Set(currentDoc.draft().bindings.map(b=>b.id)),features=editor.getSnapshot().filter(f=>ids.has(String(f.id))) as Feature<Polygon>[];queueMicrotask(()=>{if(!disposed&&draw.current===editor&&doc.current===currentDoc)action(()=>{currentDoc.replaceEditor(features,expected);},'Vertex edit applied to the draft.');});}
    });
   });
   m.on('error',unavailable);
   m.on('webglcontextlost',()=>{if(!disposed){graphicsLost=true;setReady(false);finishDrawing();setMessage('Area graphics interrupted. Draft and coordinate controls are retained. Restore graphics or Retry area map.');}});
   m.on('webglcontextrestored',()=>{if(!disposed){graphicsLost=false;restoring=true;}});
   m.on('idle',()=>{if(disposed||graphicsLost||!draw.current)return;if(restoring){restoring=false;draw.current.start();refresh('Area graphics restored. Draft retained.',false);setReady(true);}else if(redrawPending.current&&!pending.current)refresh(undefined,false);});
  }catch{if(!disposed)setMessage('Area map unavailable. Import, draft and coordinate controls are retained. Retry area map after graphics support returns.');}})();
  return ()=>{disposed=true;controller.abort();pending.current=null;const editor=draw.current;draw.current=null;map.current=null;stopGraphics?.();try{editor?.stop();}finally{m?.remove();verified?.close();}};
 },[open,releaseURL,mapRetry]);
 useEffect(()=>()=>{epoch.current++;resources.current.dispose();pending.current=null;repairBefore.current=null;},[]);
 useEffect(()=>{
  const m=map.current;if(!open||!m)return;let waiting=true;
  const apply=()=>{waiting=true;if(!m.isStyleLoaded())return;overlay(m,'area-repair',preview?.kind==='repair'?{type:'Feature',properties:{},geometry:preview.value.document.geometry}:null,'#d66d21');waiting=false;};
  const settle=()=>{if(waiting)apply();};apply();m.on('style.load',apply);m.on('idle',settle);
  return()=>{m.off('style.load',apply);m.off('idle',settle);};
 },[preview,open,ready]);
 // Finish selected-coordinate initialization before exposing the next painted
 // form. A deferred effect can overwrite the first keyboard edit on a busy map.
 useLayoutEffect(()=>{const p=points[vertex];if(p){setLon(String(p[0]));setLat(String(p[1]));}},[ring,vertex,revision]);
 useEffect(()=>{if(!doc.current)return;const bindings=doc.current.draft().bindings;if(!bindings.some(b=>b.id===ring))setRing(bindings[0].id);if(!doc.current.value.parts.some(p=>p.id===part))setPart(doc.current.value.parts[0].id);setVertex(v=>Math.max(0,Math.min(v,(bindings.find(b=>b.id===ring)?points.length:1)-1)));},[revision,ring,part]);
 useEffect(()=>{if(!open)return;const handle=(e:KeyboardEvent)=>{if(e.key==='Escape'&&pending.current){e.preventDefault();cancel();}else if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='z'&&!(e.target instanceof HTMLInputElement||e.target instanceof HTMLTextAreaElement)){e.preventDefault();if(pending.current){if(e.shiftKey)draw.current?.redo();else draw.current?.undo();}else action(()=>{if(e.shiftKey)doc.current?.redo();else doc.current?.undo();},'Draft history applied.');}};document.addEventListener('keydown',handle);return()=>document.removeEventListener('keydown',handle);},[open]);
 async function request(kind:'import'|'validate'|'repair'){
  invalidate();if(kind==='repair')repairBefore.current=inputJSON();const token=++epoch.current,base=localRevision.current,work=resources.current.request();setBusy(true);setMessage(kind==='repair'?'Preparing repair preview…':'Checking area…');
  try{const csrf=mapsIdentity?session.mutationProof():undefined;const response=await editorRequest(kind,kind==='import'?importText:inputJSON(),work.signal,csrf);if(token!==epoch.current||base!==localRevision.current)return;
   if(kind==='import'||kind==='repair'){setPreview({kind,value:response,revision:base});setMessage('Review the '+kind+' preview. The draft has not changed.');}
   else{setResult(response);setMessage('Server validation complete. Canonical geometry is ready to export; this draft is not saved.');}
  }catch(e){if(token===epoch.current){repairBefore.current=null;setMessage(work.signal.aborted?'Area request cancelled or timed out. Draft retained.':String(e));}}
  finally{work.finish();if(token===epoch.current)setBusy(false);}
 }
 function accept(){const p=preview;if(!p||p.revision!==localRevision.current)return;const before=repairBefore.current;action(()=>{const feature:AreaFeature={type:'Feature',id:crypto.randomUUID(),properties:{},geometry:p.value.document.geometry};if(p.kind==='repair'&&doc.current)doc.current.replaceShape(feature);else doc.current=AreaDocument.create(feature);const {geometry:_,...fields}=p.value.document;metadata.current=fields;metadataRaw.current=p.value.metadata_json;setName(fields.name);},p.kind==='repair'?'Repair accepted as a new draft; previous shape is retained in history.':'Imported document is now the draft.');if(p.kind==='repair'&&before){const after=inputJSON();acceptedRepair.current={before,after,preview:p.value.preview_sha256!};setRepairHistory(h=>retainRepair(h,{before,after,reason:p.value.reason}));}else acceptedRepair.current=null;}
 function vertexEdit(operation:VertexOperation){action(()=>{const d=doc.current;if(!d)throw Error('No draft');const features=d.draft().editorFeatures,f=features.find(f=>f.id===ring);if(!f)throw Error('Select a ring');f.geometry=editRingVertex(f.geometry,vertex,operation);d.replaceEditor(features);},'Vertex edit applied to the draft.');}
 function loadSaved(value:Result){privateDraft.current=true;acceptedRepair.current=null;action(()=>{doc.current=AreaDocument.create({type:'Feature',id:crypto.randomUUID(),properties:{},geometry:value.document.geometry});const {geometry:_,...fields}=value.document;metadata.current=fields;metadataRaw.current=value.metadata_json;setName(fields.name);},'Saved canonical area loaded.');setResult(value);}
 function clearSavedDraft(reason:PrivateClearReason){
  if(reason!=='account_changed'&&!privateDraft.current){
   if(mapsIdentity){acceptedRepair.current=null;invalidate();}
   return;
  }
  finishDrawing();
  resources.current.dispose();
  privateDraft.current=false;
  acceptedRepair.current=null;
  doc.current=null;
  metadata.current={name:'Untitled area',attributes:{}};
  metadataRaw.current='{"attributes":{}}';
  setName(metadata.current.name);
  setImportText('');
  setRepairHistory([]);
  setRing('');setPart('');setVertex(0);setLon('');setLat('');
  refresh(reason==='account_changed'?'Previous account draft discarded.':'Private saved draft cleared after access changed.');
 }
 const savedControls=useSavedAreas({open,locked:drawing,version:revision,getDraft:inputJSON,getRepair:()=>acceptedRepair.current?.after===inputJSON()?acceptedRepair.current:null,loadDraft:loadSaved,onPrivateClear:clearSavedDraft,map:workspaceMap});
 useEffect(()=>onOverlayStatus(savedControls.overlayStatus),[savedControls.overlayStatus,onOverlayStatus]);
 function close(){invalidate();resources.current.dispose();finishDrawing();setOpen(false);queueMicrotask(()=>opener.current?.focus());}
 useEffect(()=>{if(open&&!shown)close();},[open,shown]);
 return <>{open&&<dialog ref={dialog} className="area-studio" aria-label="Area studio" onKeyDown={e=>{
  // The dialog lives inside the sheet, which closes a level on Escape. Here Escape belongs to the studio alone.
  if(e.key!=='Escape')return;
  e.stopPropagation();if(pending.current){e.preventDefault();cancel();}
 }} onKeyDownCapture={e=>{
  if(e.key!=='Tab')return;
  // Explicitly wrap the modal boundary. Firefox can leave Tab stuck on the
  // final MapLibre attribution summary instead of wrapping its native dialog.
  const controls=Array.from(e.currentTarget.querySelectorAll<HTMLElement>('a[href],button,input,select,textarea,summary,[tabindex]')).filter(el=>el.tabIndex>=0&&!el.matches(':disabled')&&el.getClientRects().length>0);
  const first=controls[0],last=controls.at(-1),active=document.activeElement;
  if(first&&((e.shiftKey?active===first:active===last)||!e.currentTarget.contains(active))){e.preventDefault();(e.shiftKey?last:first)?.focus();}
 }} onCancel={e=>{e.preventDefault();if(pending.current)cancel();else close();}}>
  <header><h2>Area studio</h2><button aria-label="Close area studio" onClick={close}>Close</button></header>
  <div className="area-layout"><aside className="area-tools" aria-label="Area tools">
   <p>Unsaved drafts stay in this tab.</p>{savedControls.controls}<label>Area name<input value={name} onChange={e=>{if(!fitsBytes(e.target.value,NAME_BYTES)){setMessage('Area name exceeds the supported size.');return;}setName(e.target.value);metadata.current.name=e.target.value;invalidate();localRevision.current++;setRevision(localRevision.current);}}/></label>
   <div className="area-actions"><button disabled={!ready||drawing} onClick={()=>begin(doc.current?'part':'new')}>{doc.current?'Draw new part':'Draw area'}</button><button disabled={!doc.current||!ready||drawing} onClick={()=>begin('hole')}>Draw hole</button>{drawing&&<button onClick={cancel}>Cancel drawing</button>}</div>
   <label>Part receiving hole<select aria-label="Part receiving hole" value={part} disabled={drawing||!state} onChange={e=>setPart(e.target.value)}>{state?.parts.map((p,i)=><option value={p.id} key={p.id}>Part {i+1}</option>)}</select></label>
   <fieldset disabled={!state||drawing||!selected}><legend>Edit vertices</legend><label>Area ring<select aria-label="Area ring" value={ring} onChange={e=>{setRing(e.target.value);setVertex(0);}}>{draft?.bindings.map(b=><option value={b.id} key={b.id}>Part {b.partIndex+1} · {b.role} {b.ringIndex}</option>)}</select></label>
    <button onClick={()=>{draw.current?.selectFeature(ring);setMessage('Ring selected. Drag vertices or use coordinate controls.');}}>Select ring on map</button><label>Area vertex<select aria-label="Area vertex" value={vertex} onChange={e=>setVertex(Number(e.target.value))}>{points.map((_,i)=><option value={i} key={i}>Vertex {i+1}</option>)}</select></label>
    <form onSubmit={e=>{e.preventDefault();if(!lon.trim()||!lat.trim()){setMessage('Enter longitude and latitude.');return;}vertexEdit({type:'move',position:[Number(lon),Number(lat)]});}}><label>Area longitude<input value={lon} onChange={e=>setLon(e.target.value)} inputMode="decimal"/></label><label>Area latitude<input value={lat} onChange={e=>setLat(e.target.value)} inputMode="decimal"/></label><button>Apply area coordinate</button></form>
    <div className="area-actions"><button onClick={()=>vertexEdit({type:'insert-midpoint'})}>Insert vertex</button><button onClick={()=>vertexEdit({type:'remove'})}>Remove vertex</button><button onClick={()=>action(()=>{doc.current!.removeRing(ring);},'Ring removed from draft.')}>Remove hole or part</button></div>
   </fieldset>
   <div className="area-actions"><button disabled={!doc.current||drawing} onClick={()=>action(()=>{doc.current!.undo();},'Draft undo applied.')}>Undo area</button><button disabled={!doc.current||drawing} onClick={()=>action(()=>{doc.current!.redo();},'Draft redo applied.')}>Redo area</button><button disabled={!ready} onClick={()=>{const m=map.current;if(!m)return;theme.current=!theme.current;m.setStyle(assets.current+(theme.current?'dark':'streets')+'.json',{transformStyle:preserve});}}>Switch area style</button><button onClick={()=>setMapRetry(n=>n+1)}>Retry area map</button></div>
   <p aria-label="Area counts">{state?`${state.feature.geometry.type} · ${state.parts.length} parts · ${state.parts.reduce((n,p)=>n+p.holeRingIds.length,0)} holes · draft ${state.revision}`:'No geometry yet'}</p>
   {state&&<p aria-label="Approximate area preview">Approximate preview: {approximate===null?'unavailable for this draft':approximate.toFixed(2)+' m²'}. Server validation and saved WGS84 area are final.</p>}
   <div className="area-actions"><button disabled={!doc.current||drawing||busy} onClick={()=>void request('validate')}>Validate area</button><button disabled={!doc.current||drawing||busy} onClick={()=>void request('repair')}>Preview repair</button>{busy&&<button onClick={()=>{invalidate();setMessage('Area request cancelled. Draft retained.');}}>Cancel area request</button>}</div>
   <p role="status" aria-label="Area status">{message}</p>
   {result?.summary&&<div aria-label="Canonical area metrics"><p>Server WGS84 area: {result.summary.area_m2} m²</p><p>Perimeter: {result.summary.perimeter_m} m</p><p>{result.summary.shape_sha256}</p><button onClick={()=>setExportText(canonicalExport(result.document,result.metadata_json))}>Export canonical area</button></div>}
   <details><summary>Import area</summary><p>Use maps-area-v1, EPSG:4326 and document fields. Imports do not assign ownership or publication.</p><label>Area import file<input type="file" accept=".json,application/json" onChange={async e=>{invalidate();const f=e.target.files?.[0];if(!f)return;if(f.size>IMPORT_BYTES){setMessage('PAYLOAD_TOO_LARGE');return;}const generation=epoch.current;try{const text=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(await f.arrayBuffer());if(generation===epoch.current)setImportText(text);}catch{if(generation===epoch.current)setMessage('Import file must be valid UTF-8 JSON. Draft retained.');}}}/></label><label>Area import JSON<textarea aria-label="Area import JSON" value={importText} onChange={e=>{invalidate();if(!fitsBytes(e.target.value,IMPORT_BYTES)){setMessage('PAYLOAD_TOO_LARGE');return;}setImportText(e.target.value);}}/></label><button disabled={drawing||busy||!importText} onClick={()=>void request('import')}>Preview import</button></details>
   {preview&&<div className="area-preview" aria-label="Area preview"><h3>{preview.kind==='repair'?'Repair preview':'Import preview'}</h3><p>{preview.value.reason}</p><p>Candidate: {preview.value.document.geometry.type}; {preview.value.summary?`${preview.value.summary.parts} parts, ${preview.value.summary.holes} holes, ${preview.value.summary.area_m2} m²`:'geometry and metadata shown below'}. Draft remains unchanged.</p><pre>{documentJSON(preview.value.document.name,preview.value.document.geometry,preview.value.metadata_json)}</pre><button disabled={drawing} onClick={accept}>{preview.kind==='repair'?'Accept repair':'Use imported draft'}</button><button onClick={()=>{repairBefore.current=null;setPreview(null);setMessage('Preview declined. Draft unchanged.');}}>Decline preview</button></div>}
   {exportText&&<div aria-label="Area export"><label>Canonical export JSON<textarea aria-label="Canonical export JSON" readOnly value={exportText}/></label><button onClick={()=>{const u=resources.current.objectURL(new Blob([exportText],{type:'application/json'})),a=document.createElement('a');a.href=u;a.download='area.json';try{a.click();}catch{resources.current.releaseURL(u);setMessage('Download unavailable. The canonical JSON is retained above.');}}}>Download area JSON</button></div>}
   <details><summary>Draft geometry and repair history</summary><p>Undo and repair history are limited; older entries expire during long sessions.</p><pre aria-label="Area draft">{state?JSON.stringify(state).slice(0,-1)+',"metadata":'+metadataJSON(metadata.current.name,metadataRaw.current)+'}':'null'}</pre><pre aria-label="Area repair history">{JSON.stringify(repairHistory)}</pre></details>
  </aside><div className="area-map" ref={element} aria-label="Area drawing map"/></div>
 </dialog>}</>;
}
