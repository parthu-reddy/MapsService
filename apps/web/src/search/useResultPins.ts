import {useEffect,useRef} from 'react';
import {createMapPin} from '@labouffe/ui';
import {Marker,type Map as MapGL} from 'maplibre-gl';

const DOT='<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24"><circle cx="12" cy="12" r="6" fill="currentColor"/></svg>';
export type ResultPin={id:string;point:[number,number]};
/** A pin on the map for each listed result, while the list is shown. The list is what a keyboard and a screen reader
 * use, so the pins are hidden from them. `raised` is the result the visitor points at. */
export function useResultPins(map:MapGL|null,pins:readonly ResultPin[],raised:string|null,choose:(id:string)=>void){
 const latest=useRef(choose);latest.current=choose;
 const shown=useRef(new Map<string,HTMLElement>());
 useEffect(()=>{
  if(!map)return;
  const markers=pins.map(pin=>{
   const element=document.createElement('div');element.className='result-pin';element.setAttribute('aria-hidden','true');
   element.appendChild(createMapPin({tone:'customer',size:32,icon:DOT}));
   // The press stops here, so that the map does not also take it for a tap on what lies under the pin.
   element.addEventListener('click',event=>{event.stopPropagation();latest.current(pin.id);});
   shown.current.set(pin.id,element);
   return new Marker({element}).setLngLat(pin.point).addTo(map);
  });
  return ()=>{shown.current.clear();for(const marker of markers)marker.remove();};
 },[map,pins]);
 useEffect(()=>{for(const [id,element] of shown.current)element.classList.toggle('raised',id===raised);},[map,pins,raised]);
}
