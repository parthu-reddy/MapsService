import {useCallback,useEffect,useRef,useState,type RefObject} from 'react';
import type {Map as MapGL} from 'maplibre-gl';
import {cameraIsPublic,coordinateMessage,keepClear as makeRoom,viewOf} from './camera';
import type {Space} from '../shell/space';
import {coordinate,viewLink,type Filters,type MapScope,type PublicSelection,type Theme,type View} from './model';
import {rememberView} from './view-state';

/** The public camera: what the tab remembers, what a link shares, and when both are paused. `scope` is undefined where
 * the visitor has no choice of coverage. */
export function useCamera({map,start,theme,filters,selection,scope,isCountry,sensitiveLocation,locating}:{
 map:RefObject<MapGL|null>;start:View;theme:Theme;filters:Filters;selection:PublicSelection;scope:MapScope|undefined;
 isCountry:boolean;sensitiveLocation:RefObject<boolean>;locating:boolean}){
 const [view,setView]=useState<View>(start),[share,setShare]=useState('');
 const [coords,setCoords]=useState<[string,string]>([String(start.lon),String(start.lat)]),[coordMessage,setCoordMessage]=useState('Longitude first, then latitude.');
 const viewRef=useRef(view),shifted=useRef<View|null>(null);viewRef.current=view;
 // Save the public camera before an authorized private projection moves it.
 // Keep the pause synchronous so a fit or style event cannot persist it.
 const publicCamera=useRef<View|null>(null);
 const [privateFocus,setPrivateFocus]=useState(false);
 const shareable=()=>cameraIsPublic({privateFocus:!!publicCamera.current,sensitiveLocation:sensitiveLocation.current,locating});
 function beginPrivateFocus(){
  if(publicCamera.current)return;
  publicCamera.current={...viewRef.current};
  setPrivateFocus(true);
  setShare('');
 }
 function returnToPublicView(){
  const saved=publicCamera.current,m=map.current;
  if(!saved||!m||sensitiveLocation.current||locating)return;
  m.stop();
  m.jumpTo({center:[saved.lon,saved.lat],zoom:saved.zoom,bearing:saved.bearing,pitch:saved.pitch});
  const restored=viewOf(m,theme);
  publicCamera.current=null;
  viewRef.current=restored;
  setView(restored);
  setPrivateFocus(false);
 }
 // The view names the shown style at once, also while the map is still restyling.
 useEffect(()=>{setView(old=>old.theme===theme?old:{...old,theme});},[theme]);
 // MapLibre can emit idle repeatedly with an identical camera. Invalidate a
 // created link only when its public view operands actually change.
 useEffect(()=>{if(shareable())rememberView(view,filters,selection,scope);},[view.lon,view.lat,view.zoom,view.bearing,view.pitch,view.theme,filters,selection.pin,selection.search,selection.tile,scope]);
 useEffect(()=>{setShare('');},[view.theme,filters,selection.pin,selection.search,selection.tile,scope]);
 useEffect(()=>{const own=shifted.current===view;shifted.current=null;if(!own)setShare('');},[view.lon,view.lat,view.zoom,view.bearing,view.pitch]);
 /** The centre after the sheet took or gave back room. The picture did not move, so a link made of it still holds. */
 function shiftView(next:View){shifted.current=next;setView(next);}
 function createLink(){if(!shareable())return '';const link=viewLink(location.origin+location.pathname,view,filters,selection,scope);setShare(link);return link;}
 function goToCoordinate(){try{const p=coordinate(...coords);map.current?.jumpTo({center:p,...(isCountry?{zoom:Math.max(14,map.current.getZoom())}:{})});setCoordMessage(coordinateMessage(p[1]));}catch(error){setCoordMessage(error instanceof Error?error.message:'Invalid coordinate.');}}
 /** Starts again at `next`, forgetting any private camera: the map is about to be built for another coverage. */
 function reset(next:View){viewRef.current=next;publicCamera.current=null;setPrivateFocus(false);setView(next);setCoords([String(next.lon),String(next.lat)]);}
 const roomy=useRef<MapGL|null>(null);
 const keepClear=useCallback((m:MapGL,space:Space)=>{makeRoom(m,space,roomy.current!==m);roomy.current=m;},[]);
 return {view,viewRef,keepClear,setView,shiftView,share,setShare,createLink,privateFocus,beginPrivateFocus,returnToPublicView,coords,setCoords,coordMessage,goToCoordinate,reset};
}
