import {createMapPin} from '@labouffe/ui';
import {Marker,type Map as MapGL} from 'maplibre-gl';

const DOT='<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24"><circle cx="12" cy="12" r="7" fill="currentColor"/></svg>';
/** The dropped pin. A marker, so a change of style keeps it. MapLibre places the outer element; the pin inside it drops. */
export function pinMarker(map:MapGL,point:[number,number]){
 return marker(map,point,DOT);
}
const CALENDAR='<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><path d="M8 2v4M16 2v4M3 10h18M9 16l2 2 4-4"/><rect x="3" y="4" width="18" height="18" rx="2"/></svg>';
/** The provider whose card is open, with the calendar that all of ours have. */
export const servicePin=(map:MapGL,point:[number,number])=>marker(map,point,CALENDAR);
const AIM='<svg xmlns="http://www.w3.org/2000/svg" width="44" height="44" viewBox="0 0 44 44" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><circle cx="22" cy="22" r="13"/><path d="M22 3v10M22 31v10M3 22h10M31 22h10"/></svg>';
/** A cross in the middle of the free map, which stays there while the map moves under it. Returns how to take it away. */
export function aimAtMiddle(map:MapGL):()=>void{
 const element=document.createElement('div');element.className='map-aim';element.setAttribute('aria-hidden','true');element.innerHTML=AIM;
 const cross=new Marker({element}).setLngLat(map.getCenter()).addTo(map),follow=()=>{cross.setLngLat(map.getCenter());};
 map.on('move',follow);
 return()=>{map.off('move',follow);cross.remove();};
}
function marker(map:MapGL,point:[number,number],icon:string){
 const element=document.createElement('div');element.className='pin-marker';
 element.appendChild(createMapPin({tone:'destination',size:32,icon}));
 return new Marker({element}).setLngLat(point).addTo(map);
}
