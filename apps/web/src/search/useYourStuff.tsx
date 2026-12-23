import {useEffect,useRef,useState,useSyncExternalStore} from 'react';
import type {GeoJSONSource,Map as MapGL} from 'maplibre-gl';
import type {SavedArea} from '../areas/saved';
import {boundsOf} from '../map/uncover';
import {usePrivateScope,useSession} from '../Session';
import {areaText,YourStuff} from './private-suggest';
import {LABEL} from '../shell/copy';

const SOURCE='found-private-area',FILL=SOURCE+'-fill',LINE=SOURCE+'-line';
/** The lookup of the account's saved areas, registered as private content, with the opened area drawn on the map. */
export function useYourStuff(map:MapGL|null,onPrivateFocus:()=>void,onShowMap:()=>void){
 const {controller}=useSession(),drawn=useRef<SavedArea|null>(null),show=useRef((_area:SavedArea|null)=>{});
 const [store]=useState(()=>new YourStuff(controller,area=>show.current(area)));
 const data=()=>({type:'FeatureCollection' as const,features:drawn.current?[{type:'Feature' as const,properties:{},geometry:drawn.current.document.geometry}]:[]});
 function draw(){
  if(!map||!drawn.current||!map.isStyleLoaded()||map.getSource(SOURCE))return;
  map.addSource(SOURCE,{type:'geojson',data:data()});
  map.addLayer({id:FILL,type:'fill',source:SOURCE,paint:{'fill-color':'#d63384','fill-opacity':0.24}});
  map.addLayer({id:LINE,type:'line',source:SOURCE,paint:{'line-color':'#b11169','line-width':3}});
 }
 show.current=area=>{
  drawn.current=area;
  try{const source=map?.getSource(SOURCE) as GeoJSONSource|undefined;if(source)source.setData(data());else draw();}catch{/* A removed map shows nothing private. */}
  const box=area&&boundsOf([area.document.geometry.coordinates]);
  if(!map||!box)return;
  // The public view is kept first, so no link or remembered view takes the area's position.
  onPrivateFocus();onShowMap();
  // Three frames: the sheet has moved and the map knows what it leaves free.
  requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(()=>{if(drawn.current===area)map.fitBounds(box,{padding:40,maxZoom:16,duration:800,linear:true});})));
 };
 useEffect(()=>{
  if(!map)return;
  const redraw=()=>draw();map.on('idle',redraw);map.on('style.load',redraw);redraw();
  return()=>{map.off('idle',redraw);map.off('style.load',redraw);};
 },[map]);
 usePrivateScope({clear:store.clear,validate:store.validate},'private_boundaries');
 useEffect(()=>{window.addEventListener('maps-private-areas-changed',store.clear);return()=>{window.removeEventListener('maps-private-areas-changed',store.clear);store.clear();};},[store]);
 return {store,...useSyncExternalStore(store.subscribe,store.getSnapshot)};
}

export function PrivateAreaCard({area,onClose}:{area:SavedArea;onClose:()=>void}){
 return <article aria-label={LABEL.privateArea}><h3>{area.document.name}</h3><p>{LABEL.private}</p>{area.summary&&<p>Area {areaText(area.summary.area_m2)}</p>}<button onClick={onClose}>{LABEL.close}</button></article>;
}
