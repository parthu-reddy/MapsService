import {boundedResponse} from '../areas/response';
import {useEffect,useRef,useState} from 'react';
import type {Map as MapGL,GeoJSONSource} from 'maplibre-gl';
import {useSession} from '../Session';
import {emptyAreas,overlayTile,privateAreas,type PrivateAreas as Collection} from './private-areas';

const SOURCE='authorized-private-areas',FILL=SOURCE+'-fill',LINE=SOURCE+'-line';
export function PrivateAreas({map}:{map:MapGL|null}){
 const {controller,session}=useSession(),[enabled,setEnabled]=useState(false),[message,setMessage]=useState('Sign in to show your private areas.'),[collection,setCollection]=useState<Collection>(emptyAreas),[selected,setSelected]=useState(''),[retry,setRetry]=useState(0);
 const latest=useRef({collection,selected});latest.current={collection,selected};
 const epoch=useRef(0),pending=useRef(true),running=useRef(false),queued=useRef(false),refreshRef=useRef<(()=>Promise<void>)|null>(null);
 const clearRef=useRef(()=>{});clearRef.current=()=>{epoch.current++;latest.current={collection:emptyAreas(),selected:''};setCollection(latest.current.collection);setSelected('');pending.current=true;try{(map?.getSource(SOURCE) as GeoJSONSource|undefined)?.setData(latest.current.collection);}catch{/* Removed maps have no visible private state. */}setMessage('Private areas cleared. Check access to show them again.');};
 useEffect(()=>controller.register({clear:()=>clearRef.current(),validate:async()=>{await refreshRef.current?.();}}),[controller]);
 useEffect(()=>{
  if(!map)return;
  const draw=()=>{if(!map.isStyleLoaded())return;const value=latest.current;let source=map.getSource(SOURCE) as GeoJSONSource|undefined;
   if(!source){map.addSource(SOURCE,{type:'geojson',data:value.collection});source=map.getSource(SOURCE) as GeoJSONSource;pending.current=true;}
   if(!map.getLayer(FILL))map.addLayer({id:FILL,type:'fill',source:SOURCE,paint:{'fill-color':'#d63384','fill-opacity':0.24}});
   if(!map.getLayer(LINE))map.addLayer({id:LINE,type:'line',source:SOURCE,paint:{'line-color':'#b11169','line-width':2}});
   if(map.getStyle().layers?.at(-1)?.id!==LINE)map.moveLayer(LINE);
   if(pending.current){pending.current=false;source.setData(value.collection);map.setPaintProperty(LINE,'line-width',['case',['==',['get','id'],value.selected],5,2]);}
  };
  map.on('idle',draw);map.on('style.load',draw);draw();return()=>{map.off('idle',draw);map.off('style.load',draw);};
 },[map]);
 useEffect(()=>{pending.current=true;if(map?.isStyleLoaded())map.triggerRepaint();},[map,collection,selected]);
 useEffect(()=>{
  epoch.current++;if(!enabled||!session?.authenticated){clearRef.current();return;}if(!map)return;
  let disposed=false;
  const refresh=async()=>{
   if(disposed||document.visibilityState!=='visible'||!navigator.onLine)return;
   if(running.current){queued.current=true;return;}running.current=true;const token=++epoch.current;
   try{const result=await controller.privateRead(async signal=>{
    const bounds=map.getBounds(),tile=overlayTile(bounds.getWest(),bounds.getSouth(),bounds.getEast(),bounds.getNorth(),map.getZoom());
    const response=await fetch(import.meta.env.BASE_URL+'api/v1/areas/overlay/'+tile,{credentials:'same-origin',cache:'no-store',signal});
    if(!response.ok||response.headers.get('cache-control')!=='private, no-store'||!response.headers.get('content-type')?.startsWith('application/geo+json'))throw Error('Private area access is unavailable.');
    const raw=await boundedResponse(response,signal,524288);return privateAreas(JSON.parse(raw));
   });if(disposed||token!==epoch.current)return;
    const choice=result.features.some(f=>f.id===latest.current.selected)?latest.current.selected:'';latest.current={collection:result,selected:choice};setCollection(result);setSelected(choice);pending.current=true;map.triggerRepaint();setMessage(result.features.length?`${result.features.length} private areas checked.`:'No permitted private areas in this view.');
   }catch{if(!disposed&&token===epoch.current){clearRef.current();setMessage('Private areas are unavailable. Refresh areas to check access again.');}}
   finally{running.current=false;if(queued.current){queued.current=false;void refreshRef.current?.();}}
  };
  refreshRef.current=refresh;
  const changed=()=>{epoch.current++;void refresh();};map.on('moveend',changed);window.addEventListener('maps-private-areas-changed',changed);void refresh();
  return()=>{disposed=true;epoch.current++;if(refreshRef.current===refresh)refreshRef.current=null;map.off('moveend',changed);window.removeEventListener('maps-private-areas-changed',changed);};
 },[map,enabled,session?.authenticated,session?.subject,controller,retry]);
 return <><label><input type="checkbox" checked={enabled} disabled={!session?.authenticated} onChange={e=>setEnabled(e.target.checked)}/>My areas <small>{session?.authenticated?'Current permitted saved areas':'Sign in required'}</small></label>{enabled&&<><button onClick={()=>setRetry(n=>n+1)}>Refresh private areas</button><p role="status" aria-label="Private areas status">{message}</p><ul aria-label="Private areas">{collection.features.map(f=><li key={f.properties.id}><button data-area-id={f.properties.id} aria-pressed={selected===f.properties.id} onClick={()=>setSelected(f.properties.id)}>{f.properties.name} · revision {f.properties.revision}</button></li>)}</ul></>}</>;
}
