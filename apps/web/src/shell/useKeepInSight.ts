import {useEffect} from 'react';
import type {Map as MapGL} from 'maplibre-gl';
import {BY_CARD} from '../map/camera';
import {freeSpace,underSheet,WIDE} from './space';

/** The camera moves only for a pin that the opening sheet would cover, once the map has been told what is free. `key` is
 * new for each pin that is to be seen, and undefined while there is none. */
export function useKeepInSight(map:MapGL|null,point:[number,number]|undefined,key:string|number|undefined){
 useEffect(()=>{
  if(!map||!point||key===undefined)return;
  let frame=requestAnimationFrame(()=>{frame=requestAnimationFrame(()=>{
   const height=window.innerHeight,space=freeSpace(window.matchMedia(WIDE).matches,{sheet:height/2,list:false},height);
   if(underSheet(map.project(point),space,height))map.easeTo({center:point,duration:600},BY_CARD);
  });});
  return()=>cancelAnimationFrame(frame);
 },[map,key]);
}
