import {useRef,useState} from 'react';
import type {Map as MapGL} from 'maplibre-gl';
import {pressMeaning,type Picker} from './gestures';

type Press={point:{x:number;y:number};lngLat:{lng:number;lat:number}};
/** Decides what a press on the map does. The map keeps the first `press` it was given, so it reads refs only. */
export function useMapGestures(actions:{wait:()=>void;coordinate:(at:Press['lngLat'])=>void;select:(map:MapGL,at:Press['point'])=>void}){
 const [picker,setPicker]=useState<Picker>(null);
 const current=useRef({picker,actions});current.current={picker,actions};
 function press(map:MapGL,event:Press,interactive:boolean){
  const {picker:waiting,actions:act}=current.current,meaning=pressMeaning(interactive,waiting);
  if(meaning==='wait')act.wait();
  else if(meaning==='coordinate'){act.coordinate(event.lngLat);setPicker(null);}
  else act.select(map,event.point);
 }
 return {picker,setPicker,press};
}
