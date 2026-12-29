import {useEffect,useLayoutEffect,useRef,useState,useMemo,type ChangeEvent,type FormEvent,type KeyboardEvent as ReactKeyboardEvent,type RefObject} from 'react';
import {Map as MapGL,NavigationControl,addProtocol,type GeoJSONSource,type RequestParameters} from 'maplibre-gl';
import {TerraDraw,TerraDrawPolygonMode,TerraDrawSelectMode} from 'terra-draw';
import {TerraDrawMapLibreGLAdapter} from 'terra-draw-maplibre-gl-adapter';
import type {Feature,Polygon} from 'geojson';
import {useSession} from '../Session';
import type {PrivateClearReason} from '../session-controller';
import {mapsIdentity} from '../auth-lifecycle';
import {VerifiedAssets,loadVerified,readRelease} from '../map-assets/load';
import {AreaDocument,type AreaFeature} from './document';
import {editRingVertex,type VertexOperation} from './vertices';
import {documentJSON,editorRequest,IMPORT_BYTES,NAME_BYTES,fitsBytes,type AreaInput,type Result} from './model';
import {clearedBy,clearedMessage,draftFrom,EMPTY_METADATA,keptSelection,preserveDrawing,studioShortcut,tabWrap,typedPosition,UNTITLED,withDrawnRing,type Drawing} from './studio-rules';
import {drawStyles} from './draw-styles';
import {approximateAreaM2} from './preview';
import {useSavedAreas} from './useSavedAreas';
import {observeMapResources} from '../map/resource-observer';
import type {RepairConsent} from './saved';
import {StudioResources,repairHistory as retainRepair,type RepairRecord} from './resources';
addProtocol('verified',loadVerified);
export type AreaStudioProps={/** False once another level or tool covers the Studio panel: a modal dialog must not stay open unseen. */shown:boolean;releaseURL:string;workspaceMap:MapGL|null;open:boolean;setOpen:(open:boolean)=>void;opener:RefObject<HTMLButtonElement|null>;onOverlayStatus:(text:string)=>void};
/** The studio's state, effects and actions. AreaStudio draws them; studio-rules decides. */
export function useAreaStudio({releaseURL,workspaceMap,shown,open,setOpen,opener,onOverlayStatus}:AreaStudioProps){
 const {controller:session}=useSession();
 const [revision,setRevision]=useState(0),[message,setMessage]=useState('Create an area or import an explicit EPSG:4326 document. Drafts stay in this tab.'),[ready,setReady]=useState(false);
 const metadataRaw=useRef(EMPTY_METADATA),doc=useRef<AreaDocument|null>(null),metadata=useRef<Omit<AreaInput,'geometry'>>({name:UNTITLED,attributes:{}}),[name,setName]=useState(UNTITLED);
 const [ring,setRing]=useState(''),[part,setPart]=useState(''),[vertex,setVertex]=useState(0),[lon,setLon]=useState(''),[lat,setLat]=useState('');
 const [drawing,setDrawing]=useState(false),[busy,setBusy]=useState(false),[result,setResult]=useState<Result|null>(null),[preview,setPreview]=useState<{kind:'import'|'repair';value:Result;revision:number}|null>(null),[importText,setImportText]=useState(''),[exportText,setExportText]=useState('');
 const dialog=useRef<HTMLDialogElement>(null),element=useRef<HTMLDivElement>(null),map=useRef<MapGL|null>(null),draw=useRef<TerraDraw|null>(null),loading=useRef(false),pending=useRef<Drawing|null>(null),theme=useRef(false),assets=useRef('');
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
      if(disposed||draw.current!==editor||operation!==pending.current)return;finishDrawing();action(()=>{doc.current=withDrawnRing(doc.current,operation,captured);},'Drawing added to the draft. Validate topology and coverage before export.');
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
 useEffect(()=>{if(!doc.current)return;const kept=keptSelection(doc.current.draft().bindings,doc.current.value.parts,ring,part,points.length);if(kept.ring)setRing(kept.ring);if(kept.part)setPart(kept.part);setVertex(v=>Math.max(0,Math.min(v,kept.lastVertex)));},[revision,ring,part]);
 useEffect(()=>{if(!open)return;const handle=(e:KeyboardEvent)=>{
  const shortcut=studioShortcut(e,!!pending.current,e.target instanceof HTMLInputElement||e.target instanceof HTMLTextAreaElement);
  if(!shortcut)return;e.preventDefault();
  if(shortcut==='cancel')cancel();else if(pending.current)draw.current?.[shortcut]();else action(()=>{doc.current?.[shortcut]();},'Draft history applied.');
 };document.addEventListener('keydown',handle);return()=>document.removeEventListener('keydown',handle);},[open]);
 async function request(kind:'import'|'validate'|'repair'){
  invalidate();if(kind==='repair')repairBefore.current=inputJSON();const token=++epoch.current,base=localRevision.current,work=resources.current.request();setBusy(true);setMessage(kind==='repair'?'Preparing repair preview…':'Checking area…');
  try{const csrf=mapsIdentity?session.mutationProof():undefined;const response=await editorRequest(kind,kind==='import'?importText:inputJSON(),work.signal,csrf);if(token!==epoch.current||base!==localRevision.current)return;
   if(kind==='import'||kind==='repair'){setPreview({kind,value:response,revision:base});setMessage('Review the '+kind+' preview. The draft has not changed.');}
   else{setResult(response);setMessage('Server validation complete. Canonical geometry is ready to export; this draft is not saved.');}
  }catch(e){if(token===epoch.current){repairBefore.current=null;setMessage(work.signal.aborted?'Area request cancelled or timed out. Draft retained.':String(e));}}
  finally{work.finish();if(token===epoch.current)setBusy(false);}
 }
 function accept(){const p=preview;if(!p||p.revision!==localRevision.current)return;const before=repairBefore.current;action(()=>{const {feature,fields,raw}=draftFrom(p.value);if(p.kind==='repair'&&doc.current)doc.current.replaceShape(feature);else doc.current=AreaDocument.create(feature);metadata.current=fields;metadataRaw.current=raw;setName(fields.name);},p.kind==='repair'?'Repair accepted as a new draft; previous shape is retained in history.':'Imported document is now the draft.');if(p.kind==='repair'&&before){const after=inputJSON();acceptedRepair.current={before,after,preview:p.value.preview_sha256!};setRepairHistory(h=>retainRepair(h,{before,after,reason:p.value.reason}));}else acceptedRepair.current=null;}
 function vertexEdit(operation:VertexOperation){action(()=>{const d=doc.current;if(!d)throw Error('No draft');const features=d.draft().editorFeatures,f=features.find(f=>f.id===ring);if(!f)throw Error('Select a ring');f.geometry=editRingVertex(f.geometry,vertex,operation);d.replaceEditor(features);},'Vertex edit applied to the draft.');}
 function loadSaved(value:Result){privateDraft.current=true;acceptedRepair.current=null;action(()=>{const {feature,fields,raw}=draftFrom(value);doc.current=AreaDocument.create(feature);metadata.current=fields;metadataRaw.current=raw;setName(fields.name);},'Saved canonical area loaded.');setResult(value);}
 function clearSavedDraft(reason:PrivateClearReason){
  const cleared=clearedBy(reason,privateDraft.current,mapsIdentity);
  if(cleared!=='discard'){
   if(cleared==='forget-answers'){acceptedRepair.current=null;invalidate();}
   return;
  }
  finishDrawing();
  resources.current.dispose();
  privateDraft.current=false;
  acceptedRepair.current=null;
  doc.current=null;
  metadata.current={name:UNTITLED,attributes:{}};
  metadataRaw.current=EMPTY_METADATA;
  setName(metadata.current.name);
  setImportText('');
  setRepairHistory([]);
  setRing('');setPart('');setVertex(0);setLon('');setLat('');
  refresh(clearedMessage(reason));
 }
 const savedControls=useSavedAreas({open,locked:drawing,version:revision,getDraft:inputJSON,getRepair:()=>acceptedRepair.current?.after===inputJSON()?acceptedRepair.current:null,loadDraft:loadSaved,onPrivateClear:clearSavedDraft,map:workspaceMap});
 useEffect(()=>onOverlayStatus(savedControls.overlayStatus),[savedControls.overlayStatus,onOverlayStatus]);
 function close(){invalidate();resources.current.dispose();finishDrawing();setOpen(false);queueMicrotask(()=>opener.current?.focus());}
 useEffect(()=>{if(open&&!shown)close();},[open,shown]);
 function rename(value:string){if(!fitsBytes(value,NAME_BYTES)){setMessage('Area name exceeds the supported size.');return;}setName(value);metadata.current.name=value;invalidate();localRevision.current++;setRevision(localRevision.current);}
 // The dialog lives inside the sheet, which closes a level on Escape. Here Escape belongs to the studio alone.
 function keepEscape(e:ReactKeyboardEvent){
  if(e.key!=='Escape')return;
  e.stopPropagation();if(pending.current){e.preventDefault();cancel();}
 }
 // Explicitly wrap the modal boundary. Firefox can leave Tab stuck on the
 // final MapLibre attribution summary instead of wrapping its native dialog.
 function keepTab(e:ReactKeyboardEvent<HTMLDialogElement>){
  if(e.key!=='Tab')return;
  const controls=Array.from(e.currentTarget.querySelectorAll<HTMLElement>('a[href],button,input,select,textarea,summary,[tabindex]')).filter(el=>el.tabIndex>=0&&!el.matches(':disabled')&&el.getClientRects().length>0);
  const active=document.activeElement,wrap=tabWrap<Element>(controls,active,e.currentTarget.contains(active),e.shiftKey);
  if(wrap){e.preventDefault();(wrap.to as HTMLElement|undefined)?.focus();}
 }
 function dismiss(){if(pending.current)cancel();else close();}
 function chooseRing(id:string){setRing(id);setVertex(0);}
 function selectRing(){draw.current?.selectFeature(ring);setMessage('Ring selected. Drag vertices or use coordinate controls.');}
 function applyCoordinate(e:FormEvent){e.preventDefault();const position=typedPosition(lon,lat);if(!position){setMessage('Enter longitude and latitude.');return;}vertexEdit({type:'move',position});}
 function removeRing(){action(()=>{doc.current!.removeRing(ring);},'Ring removed from draft.');}
 function undo(){action(()=>{doc.current!.undo();},'Draft undo applied.');}
 function redo(){action(()=>{doc.current!.redo();},'Draft redo applied.');}
 function switchStyle(){const m=map.current;if(!m)return;theme.current=!theme.current;m.setStyle(assets.current+(theme.current?'dark':'streets')+'.json',{transformStyle:preserveDrawing});}
 function retryMap(){setMapRetry(n=>n+1);}
 function cancelRequest(){invalidate();setMessage('Area request cancelled. Draft retained.');}
 async function readImportFile(e:ChangeEvent<HTMLInputElement>){invalidate();const f=e.target.files?.[0];if(!f)return;if(f.size>IMPORT_BYTES){setMessage('PAYLOAD_TOO_LARGE');return;}const generation=epoch.current;try{const text=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(await f.arrayBuffer());if(generation===epoch.current)setImportText(text);}catch{if(generation===epoch.current)setMessage('Import file must be valid UTF-8 JSON. Draft retained.');}}
 function typeImport(value:string){invalidate();if(!fitsBytes(value,IMPORT_BYTES)){setMessage('PAYLOAD_TOO_LARGE');return;}setImportText(value);}
 function declinePreview(){repairBefore.current=null;setPreview(null);setMessage('Preview declined. Draft unchanged.');}
 function download(){const u=resources.current.objectURL(new Blob([exportText],{type:'application/json'})),a=document.createElement('a');a.href=u;a.download='area.json';try{a.click();}catch{resources.current.releaseURL(u);setMessage('Download unavailable. The canonical JSON is retained above.');}}
 return {dialog,element,name,message,ready,drawing,busy,result,preview,importText,exportText,setExportText,ring,part,setPart,vertex,setVertex,lon,setLon,lat,setLat,state,draft,selected,points,approximate,repairHistory,
  metadataName:metadata.current.name,metadataRaw:metadataRaw.current,hasDraft:!!doc.current,controls:savedControls.controls,
  rename,keepEscape,keepTab,dismiss,close,begin,cancel,chooseRing,selectRing,applyCoordinate,vertexEdit,removeRing,undo,redo,switchStyle,retryMap,request,cancelRequest,readImportFile,typeImport,accept,declinePreview,download};
}
