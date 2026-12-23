import {Marker,type Map as MapGL} from 'maplibre-gl';
import {accuracyPixels} from './location';

/** A dot inside the circle the device says it is somewhere in. A marker, so a change of style keeps it; it lies on the
 * ground, so it tilts with the map, and it takes no presses. */
export function locationMarker(map:MapGL,point:[number,number],accuracy:number){
 const element=document.createElement('div');element.className='location-dot';
 const circle=element.appendChild(document.createElement('i'));
 let lat=point[1],metres=accuracy;
 // Past a few screens across, the circle covers everything either way.
 const size=()=>{circle.style.width=circle.style.height=Math.min(4096,2*accuracyPixels(metres,lat,map.getZoom()))+'px';};
 const marker=new Marker({element,pitchAlignment:'map',rotationAlignment:'map'}).setLngLat(point).addTo(map);
 map.on('zoom',size);size();
 return {move(next:[number,number],nextAccuracy:number){lat=next[1];metres=nextAccuracy;marker.setLngLat(next);size();},remove(){map.off('zoom',size);marker.remove();}};
}
