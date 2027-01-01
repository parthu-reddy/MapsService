import {useCallback,useEffect,useMemo,useRef,useState,type RefObject} from 'react';
import type {ExpressionSpecification,GeoJSONSource,Map as MapGL} from 'maplibre-gl';
import {GROUPS} from '../search/groups';
import {checkPlacesPage,discoveryRequest,type PlaceInView,type PlacesPage} from './discovery';
import {placeImages,placeImage} from './place-images';
import {createPlaces,placeFeatures,placesIn,unlinked,type Box,type InView,type Looking} from './places-in-view';
import type {ReleaseClient} from './release';

/** The lowest layer of our own places (useBusinessPlaces); these stay beneath it. */
export const OURS_LOWEST='business-places-small';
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

function fade(map:MapGL,faded:boolean){
 const to=faded?.35:1;
 if(map.getLayer(MARKS)){map.setPaintProperty(MARKS,'icon-opacity',to);map.setPaintProperty(MARKS,'text-opacity',to);}
 if(map.getLayer(DOTS)){map.setPaintProperty(DOTS,'circle-opacity',to);map.setPaintProperty(DOTS,'circle-stroke-opacity',to);}
}
/** The places we know in the part of the map on screen, from the index, drawn in place of the map's own icons; with
 * `groups`, only those and nothing else. `chosen` is drawn by its card. `linked` are the ids of places that our own layer
 * draws, so that a business is there once; they come back the moment that ours go. `faded`: something else is looked for,
 * and these stay only to find one's way. */
export function usePlacesInView({map,styled,release,available,groups,chosen,linked,faded=false,theme}:{map:MapGL|null;styled:RefObject<MapGL|null>;release?:ReleaseClient;available:boolean;groups:readonly string[];chosen:string|null;linked?:ReadonlySet<string>;faded?:boolean;theme:string}){
 const [answer,setState]=useState<InView>(EMPTY),[visible,setVisible]=useState<PlaceInView[]>([]);
 const state=useMemo(()=>unlinked(answer,linked),[answer,linked]);
 const latest=useRef({state,groups,chosen,faded});latest.current={state,groups,chosen,faded};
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
   const under=map.getLayer(OURS_LOWEST)?OURS_LOWEST:undefined;
   map.addSource(SOURCE,{type:'geojson',attribution:CREDIT,data:{type:'FeatureCollection',features:[]}});
   // Under a choice every place shows at least as a dot, also where its mark would lie over another one.
   map.addLayer({id:DOTS,type:'circle',source:SOURCE,paint:{'circle-color':colour,'circle-radius':4.5,'circle-stroke-color':paper,'circle-stroke-width':1.5}},under);
   map.addLayer({id:MARKS,type:'symbol',source:SOURCE,layout:{'icon-image':['concat',placeImage(''),['get','group']],'icon-padding':1,'symbol-sort-key':['get','order'],
    'text-field':['get','name'],...(font?{'text-font':font}:{}),'text-size':['interpolate',['linear'],['zoom'],13,11,17,13],'text-max-width':9,'text-variable-anchor':['top','bottom','left','right'],'text-radial-offset':1.25,'text-justify':'auto','text-optional':true,'text-padding':3},
    paint:{'text-color':ink,'text-halo-color':paper,'text-halo-width':1.6}},under);
   fade(map,latest.current.faded);draw(map);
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
 useEffect(()=>{if(map)fade(map,faded);},[map,faded]);
 const choice=groups.join();
 useEffect(()=>{if(map)keeper.current?.look(looking(map,groups));},[map,choice]);
 useEffect(()=>{if(map){draw(map);count(map);}},[map,state,choice,chosen,theme,draw,count]);
 return {...state,visible,retry:()=>{if(map)keeper.current?.retry(looking(map,groups));}};
}
export type PlacesShown=ReturnType<typeof usePlacesInView>;
