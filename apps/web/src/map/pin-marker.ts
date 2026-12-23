import {createMapPin} from '@labouffe/ui';
import {Marker,type Map as MapGL} from 'maplibre-gl';

const DOT='<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24"><circle cx="12" cy="12" r="7" fill="currentColor"/></svg>';
/** The dropped pin. A marker, so a change of style keeps it. MapLibre places the outer element; the pin inside it drops. */
export function pinMarker(map:MapGL,point:[number,number]){
 const element=document.createElement('div');element.className='pin-marker';
 element.appendChild(createMapPin({tone:'destination',size:32,icon:DOT}));
 return new Marker({element}).setLngLat(point).addTo(map);
}
