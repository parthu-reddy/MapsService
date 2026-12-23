import {useEffect,useRef} from 'react';
import type {LngLat,Map as MapGL,MapMouseEvent} from 'maplibre-gl';
import {dropGesture,otherRouteAt} from './gestures';

type Press={point:{x:number;y:number}};
/** Decides what a press on the map does. The map keeps the first `press` it was given, so it reads refs only. While the
 * view moves, the features under the finger are not the ones on screen. */
export function useMapGestures(actions:{wait:()=>void;select:(map:MapGL,at:Press['point'])=>void}){
 const current=useRef(actions);current.current=actions;
 function press(map:MapGL,event:Press,interactive:boolean){
  if(!interactive)current.current.wait();
  else if(otherRouteAt(map,event.point)===null)current.current.select(map,event.point);
 }
 return {press};
}

/** Long press and right-click on the living map. The click that would end such a gesture stops here, so no listener on
 * the map takes it for a tap. */
export function useDropGestures(map:MapGL|null,allowed:()=>boolean,drop:(at:LngLat)=>void){
 const latest=useRef({allowed,drop});latest.current={allowed,drop};
 useEffect(()=>{
  if(!map)return;
  const canvas=map.getCanvas(),root=map.getContainer();
  const gesture=dropGesture<LngLat>(at=>latest.current.drop(at),()=>latest.current.allowed());
  const down=(e:PointerEvent)=>{
   // A stop's pin is held to drag it, so it starts no drop.
   const on=e.target instanceof Element&&map.getCanvasContainer().contains(e.target)&&!e.target.closest('.stop-pin'),box=canvas.getBoundingClientRect();
   gesture.down(e,on?map.unproject([e.clientX-box.left,e.clientY-box.top]):null);
  };
  const click=(e:Event)=>{if(gesture.swallowsClick())e.stopPropagation();};
  const menu=(e:MapMouseEvent)=>gesture.contextmenu(e.lngLat);
  const listen=[['pointerdown',down],['pointermove',gesture.move],['pointerup',gesture.up],['pointercancel',gesture.up],['keydown',gesture.key]] as [string,EventListener][];
  for(const [type,run] of listen)window.addEventListener(type,run,true);
  root.addEventListener('click',click,true);map.on('contextmenu',menu);
  return ()=>{gesture.stop();for(const [type,run] of listen)window.removeEventListener(type,run,true);root.removeEventListener('click',click,true);map.off('contextmenu',menu);};
 },[map]);
}
