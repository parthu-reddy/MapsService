import {useCallback,useEffect,useRef,useState,type RefObject} from 'react';
import type {ExpressionSpecification,GeoJSONSource,Map as MapGL} from 'maplibre-gl';
import {GROUPS} from '../search/groups';
import {checkPlacesPage,discoveryRequest,type PlaceInView,type PlacesPage} from './discovery';
import {placeImages,placeImage} from './place-images';
import {createPlaces,placeFeatures,placesIn,type Box,type InView,type Looking} from './places-in-view';
import type {ReleaseClient} from './release';

const SOURCE='places-in-view',MARKS='places-in-view',DOTS='places-in-view-dots',OWN='pois';
/** Our index holds both sources' places. The map's credit names this one while they are drawn. */
const CREDIT='© Overture Maps Foundation';
const EMPTY:InView={places:[],groups:[],problem:'',known:false,more:false};
const looking=(map:MapGL,groups:readonly string[]):Looking=>{const b=map.getBounds();return {box:[b.getWest(),b.getSouth(),b.getEast(),b.getNorth()] as Box,zoom:map.getZoom(),groups};};
/** The map's own icons stand in until ours have come, and when they do not come; never beside a choice of groups. */
export const ownPlaces=(state:InView,groups:readonly string[])=>!groups.length&&(!state.known||!!state.problem);

/** The typeface the map writes its own places in, so that ours look like part of it. */
export const mapFont=(map:MapGL)=>(map.getLayer(OWN)?map.getLayoutProperty(OWN,'text-font'):undefined) as string[]|undefined;
type Drawn={getLayer(id:string):unknown;queryRenderedFeatures(box:[[number,number],[number,number]],options:{layers:string[]}):{properties:Record<string,unknown>}[]};
/** The place whose mark is at this point of the screen, or null. */
export function placeAt(map:Drawn,{x,y}:{x:number;y:number}):string|null{
 const layers=[MARKS,DOTS].filter(id=>map.getLayer(id));if(!layers.length)return null;
 const id=map.queryRenderedFeatures([[x-6,y-6],[x+6,y+6]],{layers})[0]?.properties.id;
 return typeof id==='string'?id:null;
}

/** The places we know in the part of the map on screen, from the index, drawn in place of the map's own icons; with
 * `groups`, only those and nothing else. `chosen` is drawn by its card. */
export function usePlacesInView({map,styled,release,available,groups,chosen,theme}:{map:MapGL|null;styled:RefObject<MapGL|null>;release?:ReleaseClient;available:boolean;groups:readonly string[];chosen:string|null;theme:string}){
 const [state,setState]=useState<InView>(EMPTY),[visible,setVisible]=useState<PlaceInView[]>([]);
 const latest=useRef({state,groups,chosen});latest.current={state,groups,chosen};
 const keeper=useRef<ReturnType<typeof createPlaces>|null>(null);
 const draw=useCallback((m:MapGL)=>{
  const {state,groups,chosen}=latest.current,own=ownPlaces(state,groups);
  (m.getSource(SOURCE) as GeoJSONSource|undefined)?.setData({type:'FeatureCollection',features:own?[]:placeFeatures(state.places,chosen)});
  if(m.getLayer(DOTS))m.setLayoutProperty(DOTS,'visibility',groups.length?'visible':'none');
  if(m.getLayer(OWN))m.setLayoutProperty(OWN,'visibility',own?'visible':'none');
 },[]);
 useEffect(()=>{
  if(!map||!available)return;
  const install=()=>{
   if(styled.current!==map||map.getSource(SOURCE))return;
   const token=(name:string)=>getComputedStyle(document.documentElement).getPropertyValue(name).trim(),paper=token('--color-paper'),ink=token('--color-ink');
   placeImages(map,paper);
   const font=mapFont(map);
   const colour=['match',['get','group'],...GROUPS.flatMap(group=>[group.value,group.colour]),ink] as unknown as ExpressionSpecification;
   map.addSource(SOURCE,{type:'geojson',attribution:CREDIT,data:{type:'FeatureCollection',features:[]}});
   // Under a choice every place shows at least as a dot, also where its mark would lie over another one.
   map.addLayer({id:DOTS,type:'circle',source:SOURCE,paint:{'circle-color':colour,'circle-radius':4.5,'circle-stroke-color':paper,'circle-stroke-width':1.5}});
   map.addLayer({id:MARKS,type:'symbol',source:SOURCE,layout:{'icon-image':['concat',placeImage(''),['get','group']],'icon-padding':1,'symbol-sort-key':['get','order'],
    'text-field':['get','name'],...(font?{'text-font':font}:{}),'text-size':['interpolate',['linear'],['zoom'],13,11,17,13],'text-max-width':9,'text-variable-anchor':['top','bottom','left','right'],'text-radial-offset':1.25,'text-justify':'auto','text-optional':true,'text-padding':3},
    paint:{'text-color':ink,'text-halo-color':paper,'text-halo-width':1.6}});
   draw(map);
  };
  const pointer=()=>{map.getCanvas().style.cursor='pointer';},plain=()=>{map.getCanvas().style.cursor='';};
  // `styled` is set on the same event by a listener that was there first.
  install();map.on('style.load',install);map.on('mouseenter',MARKS,pointer);map.on('mouseleave',MARKS,plain);
  return()=>{map.off('style.load',install);map.off('mouseenter',MARKS,pointer);map.off('mouseleave',MARKS,plain);};
 },[map,available,styled,draw]);
 const count=useCallback((m:MapGL)=>setVisible(placesIn(latest.current.state.places,looking(m,[]).box)),[]);
 useEffect(()=>{
  if(!map||!available)return;
  const box=createPlaces({ask:async(params,signal)=>checkPlacesPage(await discoveryRequest<PlacesPage>('places',params,signal,release)),onChange:setState});
  keeper.current=box;
  const look=()=>{box.look(looking(map,latest.current.groups));count(map);};
  look();map.on('moveend',look);
  return()=>{map.off('moveend',look);box.stop();keeper.current=null;setState(EMPTY);setVisible([]);};
 },[map,available,release,count]);
 const choice=groups.join();
 useEffect(()=>{if(map)keeper.current?.look(looking(map,groups));},[map,choice]);
 useEffect(()=>{if(map){draw(map);count(map);}},[map,state,choice,chosen,theme,draw,count]);
 return {...state,visible,retry:()=>{if(map)keeper.current?.retry(looking(map,groups));}};
}
export type PlacesShown=ReturnType<typeof usePlacesInView>;
