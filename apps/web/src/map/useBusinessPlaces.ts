import {useCallback,useEffect,useMemo,useRef,useState,type RefObject} from 'react';
import type {FilterSpecification,GeoJSONSource,Map as MapGL} from 'maplibre-gl';
import {BUSINESS_PIN,BUSINESS_SMALL,businessImages} from './business-images';
import {askBusinessPlaces,businessFeatures,createBusinessPlaces,linkedTo,NONE,oursIn,type BusinessPlace,type Ours} from './business-places';
import type {Box} from './places-in-view';
import {mapFont,OURS_LOWEST as SMALL} from './usePlacesInView';

const SOURCE='business-places',MARKS='business-places',GROUPS='business-places-group',COUNTS='business-places-count';
/** Only the pins of a search are gathered where many lie together; a small mark stands for each of the others. */
const GATHERED={cluster:true,clusterRadius:44,clusterMaxZoom:15},ALONE=['!',['has','point_count']] as unknown as FilterSpecification;
const boxOf=(map:MapGL):Box=>{const b=map.getBounds();return [b.getWest(),b.getSouth(),b.getEast(),b.getNorth()];};
type Drawn={getLayer(id:string):unknown;queryRenderedFeatures(box:[[number,number],[number,number]],options:{layers:string[]}):{properties:Record<string,unknown>}[]};
/** Our place at this point of the screen, or null. Asked before the open places, because ours lie on top. */
export function businessAt(map:Drawn,{x,y}:{x:number;y:number}):string|null{
 const layers=[MARKS,SMALL].filter(id=>map.getLayer(id));if(!layers.length)return null;
 const id=map.queryRenderedFeatures([[x-6,y-6],[x+6,y+6]],{layers})[0]?.properties.id;
 return typeof id==='string'?id:null;
}

/** Comes nearer where several of ours lie under one mark, and says whether there was one. */
export function openGroup(map:MapGL,{x,y}:{x:number;y:number}):boolean{
 if(!map.getLayer(GROUPS))return false;
 const found=map.queryRenderedFeatures([[x-6,y-6],[x+6,y+6]],{layers:[GROUPS]})[0];
 if(found?.geometry.type!=='Point')return false;
 const center=found.geometry.coordinates as [number,number];
 void (map.getSource(SOURCE) as GeoJSONSource).getClusterExpansionZoom(Number(found.properties.cluster_id)).then(zoom=>map.easeTo({center,zoom:zoom+.2,duration:500}),()=>{/* the search has changed meanwhile */});
 return true;
}
/** The places that can be booked in the part of the map on screen, in layers of their own above the open ones. `linked` goes
 * to the open layer, which leaves those out; it is empty as long as ours are not there. Both follow the same state of the page, so a pin never
 * goes before the other one is there. `live`: what an open search of services found, which is newer than the copy and
 * takes its place. */
export function useBusinessPlaces({map,styled,available,groups,chosen,live,theme}:{map:MapGL|null;styled:RefObject<MapGL|null>;available:boolean;groups:readonly string[];chosen:string|null;live:readonly BusinessPlace[]|null;theme:string}){
 const [copy,setState]=useState<Ours>(NONE),[visible,setVisible]=useState<BusinessPlace[]>([]);
 const state=useMemo(()=>live?{places:live,more:false,on:true}:copy,[copy,live]);
 const wanted=!groups.length,latest=useRef({state,chosen,wanted,live});latest.current={state,chosen,wanted,live};
 const keeper=useRef<ReturnType<typeof createBusinessPlaces>|null>(null);
 const gathered=useRef(false);
 const draw=useCallback((m:MapGL)=>{
  const source=m.getSource(SOURCE) as GeoJSONSource|undefined,gather=!!latest.current.live;
  if(source&&gathered.current!==gather){gathered.current=gather;void source.setClusterOptions(gather?GATHERED:{...GATHERED,cluster:false});}
  source?.setData({type:'FeatureCollection',features:businessFeatures(latest.current.state.places,latest.current.chosen)});
 },[]);
 useEffect(()=>{
  if(!map||!available)return;
  const install=()=>{
   if(styled.current!==map||map.getSource(SOURCE))return;
   const token=(name:string)=>getComputedStyle(document.documentElement).getPropertyValue(name).trim(),paper=token('--color-paper'),ink=token('--color-ink');
   businessImages(map,paper,ink);
   const font=mapFont(map);
   map.addSource(SOURCE,{type:'geojson',data:{type:'FeatureCollection',features:[]}});gathered.current=false;
   // Where marks are close together the small ones stay, so no place that can be booked is lost. Each lies where the plate
   // of its large mark is, which covers it.
   map.addLayer({id:SMALL,type:'symbol',source:SOURCE,filter:ALONE,layout:{'icon-image':BUSINESS_SMALL,'icon-anchor':'bottom','icon-offset':[0,-8],'icon-allow-overlap':true,'icon-ignore-placement':true}});
   map.addLayer({id:MARKS,type:'symbol',source:SOURCE,filter:ALONE,layout:{'icon-image':BUSINESS_PIN,'icon-anchor':'bottom','icon-padding':1,
    'text-field':['get','name'],...(font?{'text-font':font}:{}),'text-size':['interpolate',['linear'],['zoom'],13,12,17,14],'text-max-width':9,'text-anchor':'top','text-offset':[0,.35],'text-optional':true,'text-padding':3},
    paint:{'text-color':ink,'text-halo-color':paper,'text-halo-width':1.8}});
   const many=['has','point_count'] as unknown as FilterSpecification;
   map.addLayer({id:GROUPS,type:'circle',source:SOURCE,filter:many,paint:{'circle-color':ink,'circle-radius':18,'circle-stroke-color':paper,'circle-stroke-width':2}});
   map.addLayer({id:COUNTS,type:'symbol',source:SOURCE,filter:many,layout:{'text-field':['get','point_count_abbreviated'],...(font?{'text-font':font}:{}),'text-size':14,'text-allow-overlap':true},paint:{'text-color':paper}});
   draw(map);
  };
  const pointer=()=>{map.getCanvas().style.cursor='pointer';},plain=()=>{map.getCanvas().style.cursor='';};
  install();map.on('style.load',install);for(const id of [MARKS,GROUPS]){map.on('mouseenter',id,pointer);map.on('mouseleave',id,plain);}
  return()=>{map.off('style.load',install);for(const id of [MARKS,GROUPS]){map.off('mouseenter',id,pointer);map.off('mouseleave',id,plain);}};
 },[map,available,styled,draw]);
 const count=useCallback((m:MapGL)=>setVisible(oursIn(latest.current.state.places,boxOf(m))),[]);
 useEffect(()=>{
  if(!map||!available)return;
  const box=createBusinessPlaces({ask:askBusinessPlaces,onChange:setState});
  keeper.current=box;
  const look=()=>{box.look({box:boxOf(map),wanted:latest.current.wanted});count(map);};
  look();map.on('moveend',look);
  return()=>{map.off('moveend',look);box.stop();keeper.current=null;setState(NONE);setVisible([]);};
 },[map,available,count]);
 useEffect(()=>{if(map)keeper.current?.look({box:boxOf(map),wanted});},[map,wanted]);
 useEffect(()=>{if(map){draw(map);count(map);}},[map,state,chosen,theme,draw,count]);
 // A search does not say which open place a provider is, so the copy does. An open pin goes only for one that is drawn.
 const linked=useMemo(()=>{const drawn=live&&new Set(live.map(place=>place.id));return linkedTo(drawn?copy.places.filter(place=>drawn.has(place.id)):copy.places);},[copy,live]);
 return {...state,on:copy.on,visible,linked,gone:useCallback((id:string)=>keeper.current?.gone(id),[])};
}
