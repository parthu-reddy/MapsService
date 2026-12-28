import {boundedResponse} from '../net/read-bounded';
import {useEffect,useRef,useState} from 'react';
import {Switch} from '@labouffe/ui';
import {Popup,type Map as MapGL,type GeoJSONSource} from 'maplibre-gl';
import {useSession} from '../Session';
import {emptyAreas,overlayTile,privateAreas,type PrivateAreas as Collection} from './private-areas';
import {anySignal} from '../signals';

const SOURCE='authorized-private-areas',FILL=SOURCE+'-fill',LINE=SOURCE+'-line';
export function PrivateAreas({map}:{map:MapGL|null}){
 const {controller,session}=useSession(),[enabled,setEnabled]=useState(false),[message,setMessage]=useState('Sign in to show your private areas.'),[collection,setCollection]=useState<Collection>(emptyAreas),[selected,setSelected]=useState(''),[retry,setRetry]=useState(0);
 const latest=useRef({collection,selected});latest.current={collection,selected};
 const epoch=useRef(0),pending=useRef(true),refreshRef=useRef<((signal?:AbortSignal)=>Promise<void>)|null>(null);
 const popup=useRef<Popup|null>(null);
 function showArea(id:string){
  const area=latest.current.collection.features.find(feature=>feature.properties.id===id);
  if(!map||!area)return;
  const [polygon]=area.geometry.type==='Polygon'?[area.geometry.coordinates]:area.geometry.coordinates;
  const [longitude,latitude]=polygon[0][0];
  popup.current?.remove();
  popup.current=new Popup({className:'private-area-popup'})
   .setLngLat([longitude,latitude])
   .setText(area.properties.name)
   .addTo(map);
  latest.current.selected=id;
  setSelected(id);
 }
 const clearRef=useRef(()=>{});clearRef.current=()=>{epoch.current++;popup.current?.remove();popup.current=null;latest.current={collection:emptyAreas(),selected:''};setCollection(latest.current.collection);setSelected('');pending.current=true;try{(map?.getSource(SOURCE) as GeoJSONSource|undefined)?.setData(latest.current.collection);}catch{/* Removed maps have no visible private state. */}setMessage('Private areas cleared. Check access to show them again.');};
 useEffect(()=>controller.register({clear:()=>clearRef.current(),validate:async signal=>{await refreshRef.current?.(signal);}}),[controller]);
 useEffect(()=>{
  if(!map)return;
  const draw=()=>{if(!map.isStyleLoaded())return;const value=latest.current;let source=map.getSource(SOURCE) as GeoJSONSource|undefined;
   if(!source){map.addSource(SOURCE,{type:'geojson',data:value.collection});source=map.getSource(SOURCE) as GeoJSONSource;pending.current=true;}
   if(!map.getLayer(FILL))map.addLayer({id:FILL,type:'fill',source:SOURCE,paint:{'fill-color':'#d63384','fill-opacity':0.24}});
   if(!map.getLayer(LINE))map.addLayer({id:LINE,type:'line',source:SOURCE,paint:{'line-color':'#b11169','line-width':2}});
   if(map.getStyle().layers?.at(-1)?.id!==LINE)map.moveLayer(LINE);
   if(pending.current){pending.current=false;source.setData(value.collection);map.setPaintProperty(LINE,'line-width',['case',['==',['get','id'],value.selected],5,2]);}
  };
  map.on('idle',draw);map.on('style.load',draw);draw();return()=>{map.off('idle',draw);map.off('style.load',draw);popup.current?.remove();popup.current=null;};
 },[map]);
 useEffect(()=>{pending.current=true;if(map?.isStyleLoaded())map.triggerRepaint();},[map,collection,selected]);
 useEffect(()=>{
  epoch.current++;if(!enabled||!session?.authenticated){clearRef.current();return;}if(!map)return;
  // Each map/account effect owns its own work. A cancelled predecessor must
  // never release or schedule the replacement account's refresh.
  let disposed=false,queued=false,job:Promise<void>|null=null;
  const lifetime=new AbortController();
  const drain=async()=>{
   while(queued&&!disposed){
    queued=false;const token=++epoch.current,started=performance.now(),run=crypto.randomUUID();
    try{
     const result=await controller.privateRead(async signal=>{
      const bounds=map.getBounds(),tile=overlayTile(bounds.getWest(),bounds.getSouth(),bounds.getEast(),bounds.getNorth(),map.getZoom());
      const combined=anySignal([signal,lifetime.signal]);
      try{
       const response=await fetch(import.meta.env.BASE_URL+'api/v1/areas/overlay/'+tile,{credentials:'same-origin',cache:'no-store',signal:combined});
       if(!response.ok||response.headers.get('cache-control')!=='private, no-store'||!response.headers.get('content-type')?.startsWith('application/geo+json'))throw Error('Private area access is unavailable.');
       const raw=await boundedResponse(response,combined,524288);return privateAreas(JSON.parse(raw));
      }catch(error){if(disposed&&lifetime.signal.aborted)return emptyAreas();throw error;}
     });
     // A newer authority or viewport check queued while this response was in
     // flight. Wait for that check before publishing any new private content.
     if(disposed||queued||token!==epoch.current)continue;
     const currentArea=result.features.find(f=>f.properties.id===latest.current.selected);
     if(!currentArea){popup.current?.remove();popup.current=null;}
     else if(popup.current?.isOpen())popup.current.setText(currentArea.properties.name);
     const choice=currentArea?.properties.id??'';
     latest.current={collection:result,selected:choice};setCollection(result);setSelected(choice);pending.current=true;map.triggerRepaint();setMessage(result.features.length?`${result.features.length} private areas checked.`:'No permitted private areas in this view.');
    }catch{
     queued=false;if(disposed)return;
     console.info(JSON.stringify({operation:'private_projection',projection:'private_areas',stage:'refresh',run_id:run,elapsed_ms:Math.max(0,Math.round(performance.now()-started)),error_kind:'access_unavailable'}));
     clearRef.current();setMessage('Private areas are unavailable. Refresh areas to check access again.');
     throw Error('Private area access unavailable');
    }
   }
  };
  const refresh=async(signal?:AbortSignal)=>{
   if(disposed)return;
   if(document.visibilityState!=='visible'||!navigator.onLine)throw Error('Private area check needs an active online tab');
   queued=true;
   if(!job)job=drain().finally(()=>{job=null;});
   // Every caller waits for the coalesced latest viewport, including session
   // validation. Its existing deadline must not be hidden behind a busy flag.
   if(!signal){await job;return;}
   let abort!:()=>void;
   const cancelled=new Promise<never>((_,reject)=>{abort=()=>reject(Error('Private area check cancelled'));signal.addEventListener('abort',abort,{once:true});if(signal.aborted)abort();});
   try{await Promise.race([job,cancelled]);}finally{signal.removeEventListener('abort',abort);}
  };
  refreshRef.current=refresh;
  const background=()=>{void refresh().catch(()=>{/* Failure already clears private state and emits safe diagnostics. */});};
  const changed=()=>{epoch.current++;background();};map.on('moveend',changed);window.addEventListener('maps-private-areas-changed',changed);background();
  return()=>{disposed=true;queued=false;lifetime.abort();epoch.current++;if(refreshRef.current===refresh)refreshRef.current=null;map.off('moveend',changed);window.removeEventListener('maps-private-areas-changed',changed);};
 },[map,enabled,session?.authenticated,session?.subject,controller,retry]);
 const hint=session?.authenticated?'Current permitted saved areas':'Sign in required';
 // The hint stays part of the switch's name: it says why the switch cannot be turned on.
 return <><Switch label={'My areas '+hint} checked={enabled} disabled={!session?.authenticated} onChange={setEnabled}><span>My areas <small>{hint}</small></span></Switch>{enabled&&<><button onClick={()=>setRetry(n=>n+1)}>Refresh private areas</button><p role="status" aria-label="Private areas status">{message}</p><ul aria-label="Private areas">{collection.features.map(f=><li key={f.properties.id}><button data-area-id={f.properties.id} aria-pressed={selected===f.properties.id} onClick={()=>showArea(f.properties.id)}>{f.properties.name} · revision {f.properties.revision}</button></li>)}</ul></>}</>;
}
