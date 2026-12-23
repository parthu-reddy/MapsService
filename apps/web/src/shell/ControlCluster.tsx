import {Box,Compass,Keyboard,Layers,LocateFixed,Maximize,Minus,Navigation,Plus} from 'lucide-react';
import {IconButton,Surface} from '@labouffe/ui';
import type {Map as MapGL} from 'maplibre-gl';
import {INDIA} from '../map/model';
import type {useLocation} from '../map/useLocation';

/** The map's own buttons, on one glass surface. Bearing and pitch are the view's, which changes when a move ends. Camera
 * moves jump under reduced motion, which MapLibre does itself. */
export function ControlCluster({map,ready,bearing,pitch,isCountry,wide,place,openLayers,openHelp}:{map:MapGL|null;ready:boolean;bearing:number;pitch:number;
 isCountry:boolean;wide:boolean;place:ReturnType<typeof useLocation>;openLayers:()=>void;openHelp:()=>void}){
 const turned=Math.abs(bearing)>0.01,tilted=pitch>0.01;
 return <Surface variant="glass-float" radius="full" elevation={2} className="map-controls" role="group" aria-label="Map controls">
  <IconButton surface="none" label="Locate me" pressed={place.shown?place.following:undefined} disabled={place.locating||(!ready&&!place.shown)} onClick={place.locate}>{place.following?<Navigation size={22}/>:<LocateFixed size={22}/>}</IconButton>
  <IconButton surface="none" label="Layers" onClick={openLayers}><Layers size={22}/></IconButton>
  {turned&&<IconButton surface="none" label="Reset north" onClick={event=>{
   // The button goes once north is up, so focus moves to its neighbour first.
   (event.currentTarget.nextElementSibling as HTMLElement|null)?.focus();map?.easeTo({bearing:0,duration:900});}}><Compass size={22} style={{transform:`rotate(${-bearing-45}deg)`}}/></IconButton>}
  <IconButton surface="none" label="Tilt map" pressed={tilted} disabled={!map} onClick={()=>map?.easeTo({pitch:map.getPitch()>0?0:60,duration:900})}><Box size={22}/></IconButton>
  {isCountry&&<IconButton surface="none" label="Fit India" disabled={!map} onClick={()=>map?.fitBounds(INDIA,{padding:35,duration:0})}><Maximize size={22}/></IconButton>}
  {wide&&<><IconButton surface="none" label="Zoom in" disabled={!map} onClick={()=>map?.zoomIn()}><Plus size={22}/></IconButton>
   <IconButton surface="none" label="Zoom out" disabled={!map} onClick={()=>map?.zoomOut()}><Minus size={22}/></IconButton>
   <IconButton surface="none" label="Keyboard shortcuts" onClick={event=>{event.currentTarget.focus();openHelp();}}><Keyboard size={22}/></IconButton></>}
 </Surface>;
}
