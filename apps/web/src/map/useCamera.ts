import {useCallback,useEffect,useRef,useState,type RefObject} from 'react';
import type {Map as MapGL} from 'maplibre-gl';
import {cameraIsPublic,keepClear as makeRoom,opening,putBack,viewOf,type Given,type Kept} from './camera';
import {levelFor} from '../shell/navigation';
import {freeSpace,WIDE,type Space} from '../shell/space';
import {viewLink,type Filters,type MapScope,type PublicSelection,type Theme,type View} from './model';
import {rememberView} from './view-state';

/** The public camera: what the tab remembers, what a link shares, and when both are paused. `scope` is undefined where
 * the visitor has no choice of coverage. */
export function useCamera({map,start,theme,filters,selection,scope,sensitiveLocation,locating}:{
 map:RefObject<MapGL|null>;start:View;theme:Theme;filters:Filters;selection:PublicSelection;scope:MapScope|undefined;
 sensitiveLocation:RefObject<boolean>;locating:boolean}){
 const [view,setView]=useState<View>(start),[share,setShare]=useState('');
 const viewRef=useRef(view),shifted=useRef<View|null>(null);viewRef.current=view;
 // Save the public camera before an authorized private projection moves it.
 // Keep the pause synchronous so a fit or style event cannot persist it.
 const publicCamera=useRef<Kept|null>(null),given=useRef<Given>(null);
 const [privateFocus,setPrivateFocus]=useState(false);
 const shareable=()=>cameraIsPublic({privateFocus:!!publicCamera.current,sensitiveLocation:sensitiveLocation.current,locating});
 function beginPrivateFocus(){
  if(publicCamera.current)return;
  const m=map.current;publicCamera.current={view:m?viewOf(m,theme):viewRef.current,space:m?.getPadding() as Space};
  setPrivateFocus(true);
  setShare('');
 }
 function returnToPublicView(){
  const saved=publicCamera.current,m=map.current;
  if(!saved||!m||sensitiveLocation.current||locating)return;
  m.stop();
  given.current=putBack(m,saved,given.current);
  const restored=viewOf(m,theme);
  publicCamera.current=null;
  viewRef.current=restored;
  setView(restored);
  setPrivateFocus(false);
 }
 const bare=()=>freeSpace(window.matchMedia(WIDE).matches,{sheet:0,list:false},window.innerHeight);
 /** The view as a page opens it: with the card of a selection, else with nothing over the map. */
 const opens=()=>levelFor(selection)!=='home'?view:opening(map.current,view,bare());
 // The view names the shown style at once, also while the map is still restyling.
 useEffect(()=>{setView(old=>old.theme===theme?old:{...old,theme});},[theme]);
 // MapLibre can emit idle repeatedly with an identical camera. Invalidate a
 // created link only when its public view operands actually change.
 useEffect(()=>{if(shareable())rememberView(opens(),filters,selection,scope);},[view.lon,view.lat,view.zoom,view.bearing,view.pitch,view.theme,filters,selection.pin,selection.search,selection.tile,selection.provider,scope]);
 useEffect(()=>{setShare('');},[view.theme,filters,selection.pin,selection.search,selection.tile,selection.provider,scope]);
 useEffect(()=>{const own=shifted.current===view;shifted.current=null;if(!own)setShare('');},[view.lon,view.lat,view.zoom,view.bearing,view.pitch]);
 /** The centre after the sheet took or gave back room. The picture did not move, so a link made of it still holds. */
 function shiftView(next:View){shifted.current=next;setView(next);}
 function createLink(){if(!shareable())return '';const link=viewLink(location.origin+location.pathname,opens(),filters,selection,scope);setShare(link);return link;}
 /** Starts again at `next`, forgetting any private camera: the map is about to be built for another coverage. */
 function reset(next:View){viewRef.current=next;publicCamera.current=null;setPrivateFocus(false);setView(next);}
 const withCard=useRef(levelFor(selection)!=='home');
 // A page that is loaded again may open with a card over it, but its view was kept for a bare map: the map is shown so
 // first, or every reload would move it by half a card.
 const keepClear=useCallback((m:MapGL,space:Space)=>{if(!given.current&&!withCard.current)given.current=makeRoom(m,bare(),null);given.current=makeRoom(m,space,given.current);},[]);
 return {view,viewRef,keepClear,setView,shiftView,share,setShare,createLink,privateFocus,beginPrivateFocus,returnToPublicView,reset};
}
