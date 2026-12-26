import {useCallback,useEffect,useRef,useState,type RefObject} from 'react';
import {Marker,type GeoJSONSource,type Map as MapGL} from 'maplibre-gl';
import {prefersReducedMotion} from '@labouffe/ui';
import {boundsOf} from '../map/uncover';
import {pointAt,type Track} from './progress';
import type {Trip} from './trip';

const TILT=50,GLIDE_MS=900;
/** The padding that puts the car in the lower part of the map, clear of the banner above it and the bar below, wherever a larger text puts them. */
export function drivingSpace(height:number,above:number,below:number){
 const room=Math.min(40,(below-above)/2),car=Math.max(above+room,Math.min(height*.63,below-room)),low=Math.max(0,Math.round(height-2*car));
 return {top:Math.max(0,Math.round(2*car-height)),bottom:low,left:0,right:0};
}
/** Where the banner ends and the bar begins, in the map. Beside the map, as on a wide screen, they cover nothing. */
function covered(view:HTMLElement|null,map:MapGL){
 const whole=map.getContainer().getBoundingClientRect(),box=(name:string)=>view?.querySelector(name)?.getBoundingClientRect(),banner=box('.drive-banner'),bar=box('.drive-bar');
 return !banner||!bar||banner.width<whole.width/2?[0,whole.height] as const:[banner.bottom-whole.top,bar.top-whole.top] as const;
}
/** Nearer on small roads and wider on fast ones, in m/s. */
export const drivingZoom=(speed:number|null)=>(speed??0)>22?15:(speed??0)>13?16:17;
/** The part of the route already driven, as a line. */
export function driven(track:Track,along:number):[number,number][]{
 if(along<=0)return [];
 const end=track.at.findIndex(at=>at>=along);
 return [...track.points.slice(0,end<0?track.points.length:end),pointAt(track,along).point];
}
const line=(coordinates:readonly [number,number][])=>({type:'FeatureCollection' as const,features:coordinates.length>1?[{type:'Feature' as const,properties:{},geometry:{type:'LineString' as const,coordinates:[...coordinates]}}]:[]});
/** A map between two styles, or one whose graphics are lost, has no sources. */
const source=(map:MapGL,id:string)=>{try{return map.getSource(id) as GeoJSONSource|undefined;}catch{return undefined;}};
const ROUTE='trip-route',DRIVEN='trip-driven',LAYERS=['trip-casing',ROUTE,DRIVEN];

/** The route ahead and the road behind in two colours. A route that the car has left is all in the second one, until there is a new one. Both come back after a new style or a new map. */
export function useTripLines(map:MapGL|null,trip:Trip){
 const {track}=trip,along=trip.joined&&trip.phase==='off_route'?track.length:trip.place?.along??0,latest=useRef({track,along});latest.current={track,along};
 // A long route is a long line, so the driven part is drawn again only after some metres.
 const drawn=Math.floor(along/10);
 function draw(m:MapGL){source(m,DRIVEN)?.setData(line(driven(latest.current.track,latest.current.along)));}
 useEffect(()=>{
  if(!map)return;
  let gone=false;const removed=()=>{gone=true;};
  const install=()=>{
   if(source(map,ROUTE))return;
   const token=(name:string)=>getComputedStyle(document.documentElement).getPropertyValue(name).trim(),layout={'line-cap':'round','line-join':'round'} as const;
   map.addSource(ROUTE,{type:'geojson',data:line(latest.current.track.points)});map.addSource(DRIVEN,{type:'geojson',data:line([])});
   map.addLayer({id:LAYERS[0],type:'line',source:ROUTE,layout,paint:{'line-color':token('--color-white'),'line-width':15}});
   map.addLayer({id:LAYERS[1],type:'line',source:ROUTE,layout,paint:{'line-color':token('--color-maps-accent-ink'),'line-width':10}});
   map.addLayer({id:LAYERS[2],type:'line',source:DRIVEN,layout,paint:{'line-color':token('--color-ink-3'),'line-width':10}});
   draw(map);
  };
  const ensure=()=>{if(map.isStyleLoaded())install();};
  ensure();map.on('remove',removed);map.on('style.load',install);map.on('idle',ensure);
  return()=>{
   map.off('remove',removed);map.off('style.load',install);map.off('idle',ensure);
   if(gone||!source(map,ROUTE))return;
   for(const id of LAYERS)if(map.getLayer(id))map.removeLayer(id);
   map.removeSource(ROUTE);map.removeSource(DRIVEN);
  };
 },[map]);
 useEffect(()=>{if(map){source(map,ROUTE)?.setData(line(track.points));draw(map);}},[map,track]);
 useEffect(()=>{if(map)draw(map);},[map,drawn]);
}

const CAR='<svg xmlns="http://www.w3.org/2000/svg" width="44" height="44" viewBox="-22 -22 44 44" aria-hidden="true"><circle r="19"/><path d="M0-12 10 11 0 5-10 11z"/></svg>',OWN={driving:true};
/** The camera of a trip: it follows the car until the visitor moves the map, and again after Recentre. With reduced motion the map stays
 * flat, north is up and it jumps. When the trip is over the map is flat, with north up, and has the room back that it had. */
export function useTripCamera(map:MapGL|null,trip:Trip,view:RefObject<HTMLElement|null>){
 const [free,setFree]=useState(false),car=useRef<Marker|null>(null),turned=useRef(0),loose=useRef(free);loose.current=free;
 const {place,speed,track}=trip,shown=useRef(place);shown.current=place;
 if(place?.bearing!=null)turned.current=place.bearing;
 const height=()=>map!.getContainer().clientHeight;
 function follow(current:MapGL,quick=false){
  const at=shown.current;if(!at)return;
  const still=prefersReducedMotion();
  current.easeTo({center:at.point,zoom:drivingZoom(speed),bearing:still?0:turned.current,pitch:still?0:TILT,padding:drivingSpace(height(),...covered(view.current,current)),duration:quick?400:GLIDE_MS,easing:t=>t},OWN);
 }
 useEffect(()=>{
  if(!map)return;
  const before=map.getPadding();let gone=false;
  const removed=()=>{gone=true;},moved=(event:object)=>{if('originalEvent' in event&&event.originalEvent)setFree(true);};
  // While the camera follows, the car is what the camera looks at, so both glide as one.
  const glide=(event:object)=>{if('driving' in event&&!loose.current)car.current?.setLngLat(map.getCenter());};
  map.on('remove',removed);map.on('movestart',moved);map.on('move',glide);
  return()=>{
   map.off('remove',removed);map.off('movestart',moved);map.off('move',glide);car.current?.remove();car.current=null;
   if(!gone){map.stop();map.jumpTo({pitch:0,bearing:0,padding:{top:0,bottom:0,left:0,right:0,...before}},OWN);}
  };
 },[map]);
 useEffect(()=>{
  if(!map||!place)return;
  let fresh=false;
  if(!car.current){
   const element=document.createElement('div');element.className='trip-car';element.innerHTML=CAR;fresh=true;
   car.current=new Marker({element,pitchAlignment:'map',rotationAlignment:'map'}).setLngLat(place.point).addTo(map);
  }
  car.current.setRotation(turned.current);
  if(free||fresh)car.current.setLngLat(place.point);
  if(!free)follow(map,fresh);
 },[map,place,free]);
 useEffect(()=>{car.current?.getElement().classList.toggle('stale',['waiting','paused'].includes(trip.phase));},[trip.phase,place]);
 return {free,
  recentre:useCallback(()=>setFree(false),[]),
  /** What is left of the route, or all of it before the car is on it. */
  overview(){
   if(!map)return;
   setFree(true);
   const left=[...(place?[place.point]:[]),...track.points.filter((_,i)=>track.at[i]>=(place?.along??0))],box=boundsOf([left]),h=height();
   // The map adds this to the padding it has, which is the one for driving.
   const has=map.getPadding();
   if(box)map.fitBounds(box,{padding:{top:Math.round(h*.25)-(has.top??0),bottom:Math.round(h*.3)-(has.bottom??0),left:40,right:40},pitch:0,bearing:0,maxZoom:16,duration:700},OWN);
  }};
}
