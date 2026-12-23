import {useEffect} from 'react';
import {createMapPin} from '@labouffe/ui';
import {Marker,type Map as MapGL} from 'maplibre-gl';
import type {PlacesStore} from './store';

const STAR='<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24"><path fill="currentColor" d="m12 2 3 6.3 6.9 1-5 4.8 1.2 6.9-6.1-3.3L5.9 21l1.2-6.9-5-4.8 6.9-1z"/></svg>';
/** A star for each starred place. It follows the store itself, not a render, so that a clear takes the stars away at once. */
export function usePlacePins(map:MapGL|null,store:PlacesStore,on:boolean){
 useEffect(()=>{
  if(!map||!on)return;
  let markers:Marker[]=[],drawn:unknown;
  const draw=()=>{
   const {places}=store.getSnapshot();
   if(places===drawn)return;
   drawn=places;for(const marker of markers)marker.remove();
   markers=places.filter(p=>p.kind==='starred').map(place=>{
    const element=document.createElement('div');element.className='place-pin';element.setAttribute('aria-hidden','true');
    element.appendChild(createMapPin({tone:'customer',size:32,icon:STAR}));
    return new Marker({element}).setLngLat(place.point).addTo(map);
   });
  };
  draw();const stop=store.subscribe(draw);
  return ()=>{stop();for(const marker of markers)marker.remove();};
 },[map,store,on]);
}
