import {useEffect,useRef} from 'react';
import {createMapPin,type MapPinTone} from '@labouffe/ui';
import {Marker,type ExpressionSpecification,type GeoJSONSource,type Map as MapGL,type MapMouseEvent} from 'maplibre-gl';
import {BY_CARD} from '../map/camera';
import type {DirectionSet} from '../map/directions';
import {otherRouteAt} from '../map/gestures';
import {keyMove,lineFeatures,roadGaps} from './options';

export type Step=[number,number]|null;
/** The calculated routes on the map, the chosen step's dot, and a press on a grey line to choose that route. */
export function useRouteMap(map:MapGL|null,result:DirectionSet|null,selected:number,step:Step,onChoose:(index:number)=>void){
 const latest=useRef({result,selected,step,onChoose});latest.current={result,selected,step,onChoose};
 const fitted=useRef('');
 function update(m:MapGL){
  const {result:set,selected:index,step:focus}=latest.current,route=set?.routes[index],leg=focus&&route?.legs[focus[0]];
  (m.getSource('directions-lines') as GeoJSONSource|undefined)?.setData({type:'FeatureCollection',features:lineFeatures(set?.routes??[],index)});
  (m.getSource('directions-gaps') as GeoJSONSource|undefined)?.setData({type:'FeatureCollection',features:(route?roadGaps(route):[]).map(gap=>({type:'Feature',properties:{},geometry:{type:'LineString',coordinates:gap.line}}))});
  const at=leg&&leg.coordinates[leg.maneuvers[focus![1]].begin_shape_index];
  (m.getSource('directions-step') as GeoJSONSource|undefined)?.setData({type:'FeatureCollection',features:at?[{type:'Feature',properties:{},geometry:{type:'Point',coordinates:at}}]:[]});
  // Each newly selected route is brought into view once; a change of style only draws it again.
  const key=route?set!.id+' '+route.id:'';
  if(!route){fitted.current='';return;}
  if(!m.getSource('directions-lines')||fitted.current===key)return;
  fitted.current=key;const points=[...route.legs.flatMap(l=>l.coordinates),...roadGaps(route).flatMap(gap=>gap.line)],xs=points.map(p=>p[0]),ys=points.map(p=>p[1]);
  // fitBounds adds this to the padding the sheet already keeps on the map.
  m.fitBounds([[Math.min(...xs),Math.min(...ys)],[Math.max(...xs),Math.max(...ys)]],{padding:45,maxZoom:16,duration:0},BY_CARD);
 }
 // The layers go on with the first route, so that they lie over what was drawn before it.
 useEffect(()=>{
  if(!map||!result)return;
  const install=()=>{if(!map.getSource('directions-lines')){
    const token=(name:string)=>getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    const mark=token('--color-maps-accent-ink'),rim=token('--color-white'),layout={'line-cap':'round','line-join':'round'} as const;
    const marked=(value:boolean):ExpressionSpecification=>['==',['get','selected'],value],chosen=marked(true),others=marked(false);
    map.addSource('directions-lines',{type:'geojson',data:{type:'FeatureCollection',features:[]}});
    map.addLayer({id:'directions-others',type:'line',source:'directions-lines',filter:others,layout,paint:{'line-color':token('--color-ink-3'),'line-width':5}});
    map.addLayer({id:'directions-others-hit',type:'line',source:'directions-lines',filter:others,paint:{'line-width':16,'line-opacity':0}});
    map.addLayer({id:'directions-glow',type:'line',source:'directions-lines',filter:chosen,layout,paint:{'line-color':mark,'line-width':18,'line-blur':8,'line-opacity':.35}});
    map.addLayer({id:'directions-selected-casing',type:'line',source:'directions-lines',filter:chosen,layout,paint:{'line-color':rim,'line-width':9}});
    map.addLayer({id:'directions-selected',type:'line',source:'directions-lines',filter:chosen,layout,paint:{'line-color':mark,'line-width':5}});
    map.addSource('directions-gaps',{type:'geojson',data:{type:'FeatureCollection',features:[]}});
    map.addLayer({id:'directions-gaps',type:'line',source:'directions-gaps',layout,paint:{'line-color':mark,'line-width':4,'line-dasharray':[0,2]}});
    map.addSource('directions-step',{type:'geojson',data:{type:'FeatureCollection',features:[]}});
    map.addLayer({id:'directions-step',type:'circle',source:'directions-step',paint:{'circle-color':token('--color-warning'),'circle-radius':7,'circle-stroke-color':rim,'circle-stroke-width':2}});
   }update(map);};
  const ensure=()=>{if(map.isStyleLoaded()&&!map.getSource('directions-lines'))install();};
  if(map.isStyleLoaded())install();
  const press=(event:MapMouseEvent)=>{
   const id=otherRouteAt(map,event.point),index=latest.current.result?.routes.findIndex(route=>route.id===id)??-1;
   if(index>=0)latest.current.onChoose(index);
  };
  map.on('style.load',install);map.on('load',install);map.on('idle',ensure);map.on('click',press);
  return ()=>{map.off('style.load',install);map.off('load',install);map.off('idle',ensure);map.off('click',press);};
 },[map,!!result]);
 useEffect(()=>{if(map?.getSource('directions-lines'))update(map);},[map,result,selected,step]);
}

export type StopPin={key:string;name:string;tone:MapPinTone;text:string;point:[number,number]};
const DOT='<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24"><circle cx="12" cy="12" r="6" fill="currentColor"/></svg>';
type Placed={marker:Marker;element:HTMLButtonElement;drawn:string;point:[number,number];wait?:ReturnType<typeof setTimeout>};
/** A pin for each chosen stop, moved by dragging it or with the arrow keys. A pin is kept while its stop is, so that it
 * keeps the focus. `onMove` answers false where the stop could not take the new place, and the pin then goes back. */
export function useStopPins(map:MapGL|null,pins:readonly StopPin[],onMove:(key:string,point:[number,number])=>boolean){
 const placed=useRef(new Map<string,Placed>()),move=useRef(onMove);move.current=onMove;
 function remove(key:string){const pin=placed.current.get(key)!;clearTimeout(pin.wait);pin.marker.remove();placed.current.delete(key);}
 function create(current:MapGL,key:string,point:[number,number]):Placed{
  const element=document.createElement('button');element.type='button';element.className='stop-pin';
  const marker=new Marker({element,draggable:true}).setLngLat(point).addTo(current),pin:Placed={marker,element,drawn:'',point};
  const commit=()=>{clearTimeout(pin.wait);const at=marker.getLngLat().wrap();if(!move.current(key,[at.lng,at.lat]))marker.setLngLat(pin.point);};
  marker.on('dragend',commit);
  // The press stops here, so that the map does not also take it for a tap on what lies under the pin.
  element.addEventListener('click',event=>event.stopPropagation());
  element.addEventListener('keydown',event=>{
   if(event.altKey||event.ctrlKey||event.metaKey)return;
   const next=keyMove(current.project(marker.getLngLat()),event.key,event.shiftKey);if(!next)return;
   // Or the map would pan as well.
   event.preventDefault();event.stopPropagation();
   marker.setLngLat(current.unproject([next.x,next.y]));clearTimeout(pin.wait);pin.wait=setTimeout(commit,400);
  });
  return pin;
 }
 useEffect(()=>{
  if(!map)return;
  for(const key of [...placed.current.keys()])if(!pins.some(pin=>pin.key===key))remove(key);
  for(const {key,name,tone,text,point} of pins){
   let pin=placed.current.get(key);
   if(!pin)placed.current.set(key,pin=create(map,key,point));
   else if(pin.point[0]!==point[0]||pin.point[1]!==point[1]){clearTimeout(pin.wait);pin.marker.setLngLat(point);pin.point=point;}
   pin.element.setAttribute('aria-label','Move '+name);
   if(pin.drawn!==tone+text){
    pin.drawn=tone+text;const face=createMapPin({tone,size:32,icon:DOT});
    if(text)face.replaceChildren(text);
    pin.element.replaceChildren(face);
   }
  }
 },[map,pins]);
 useEffect(()=>()=>{for(const key of [...placed.current.keys()])remove(key);},[map]);
}
