import {useEffect,useRef,useState,type RefObject} from 'react';
import type {Map as MapGL} from 'maplibre-gl';
import {madeRoom} from './camera';
import {headingOf,locationFix,outsideCoverage} from './location';
import {locationMarker} from './location-marker';
import {RequestEpoch} from './model';
import {forgetView} from './view-state';

const HELD='View sharing is paused to protect your location.';
const STOPPED='Following stopped. Your location stays shown in this tab. '+HELD;
const REVOKED='Location permission denied or revoked. Location cleared; pick coordinates to continue.';
/** How far, in screen pixels, another camera move may leave the fix from the middle before following ends. */
const LET_GO=40;

/** A location fix, asked for only by the Locate button; asked again while one is shown, it follows the device.
 * `sensitive` stays true after a fix, so that the camera is never remembered or shared again in this tab. Coordinates
 * live only in the marker and the camera. */
export function useLocation({map,isCountry,onAsked,onShown}:{map:RefObject<MapGL|null>;isCountry:boolean;onAsked:()=>void;onShown:()=>void}){
 const [message,setMessage]=useState('Your location is used only when you choose Locate me.'),[locating,setLocating]=useState(false);
 // `problem` is a request that failed: its message is then seen, and not only read out.
 const [shown,setShown]=useState(false),[following,setFollowing]=useState(false),[problem,setProblem]=useState(false);
 const timer=useRef<ReturnType<typeof setTimeout>|undefined>(undefined),epoch=useRef(new RequestEpoch()),marker=useRef<ReturnType<typeof locationMarker>|null>(null),sensitive=useRef(false);
 // `fixed` is where the marker is: what following starts from.
 const used=useRef(false),watching=useRef<(()=>void)|null>(null),fixed=useRef<[number,number]|null>(null);
 function say(text:string,failed=false){setMessage(text);setProblem(failed);}
 function stopWatching(){watching.current?.();watching.current=null;setFollowing(false);}
 function removeMarker(){stopWatching();marker.current?.remove();marker.current=null;setShown(false);}
 function detach(){epoch.current.next();clearTimeout(timer.current);removeMarker();setLocating(false);}
 function clear(text='Location cleared. You can browse and pick coordinates; sharing stays paused after a location fix.',failed=false){detach();say(text,failed);}
 useEffect(()=>{
  let disposed=false,permission:PermissionStatus|undefined;
  const changed=()=>{if(permission?.state==='denied')clear(REVOKED,used.current);};
  void navigator.permissions?.query({name:'geolocation'}).then(value=>{if(!disposed){permission=value;permission.addEventListener('change',changed);}}).catch(()=>{});
  return ()=>{disposed=true;permission?.removeEventListener('change',changed);watching.current?.();};
 },[]);
 /** Keeps the fix in the middle, turned the way the device is going, until the visitor moves the map elsewhere. */
 function follow(current:MapGL,start:[number,number]){
  forgetView();current.stop();
  let at=start,live=true;
  const stopped=()=>{stopWatching();say(STOPPED);};
  const moved=(event:object)=>{
   if('following' in event||madeRoom(event))return;
   const fix=current.project(at),middle=current.project(current.getCenter());
   if(Math.hypot(fix.x-middle.x,fix.y-middle.y)>LET_GO)stopped();
  };
  const show=(heading:number|null)=>current.easeTo({center:at,...(heading===null?{}:{bearing:heading}),duration:900},{following:true});
  current.on('dragstart',stopped);current.on('moveend',moved);
  const id=navigator.geolocation.watchPosition(position=>{
   if(!live)return;
   // A poor update is passed over: the last good fix stays.
   let fix:ReturnType<typeof locationFix>;try{fix=locationFix(position);}catch{return;}
   const outside=outsideCoverage(fix.point,isCountry,current.getMaxBounds());
   if(outside){removeMarker();say(outside,true);return;}
   at=fixed.current=fix.point;marker.current?.move(at,fix.accuracy);show(headingOf(position.coords.heading));
  // A watch goes on after a lost signal, so only a refusal ends following.
  },error=>{if(live&&error.code===1)clear(REVOKED,true);},{enableHighAccuracy:false,maximumAge:0});
  watching.current=()=>{live=false;navigator.geolocation.clearWatch(id);current.off('dragstart',stopped);current.off('moveend',moved);};
  setFollowing(true);say('Following your location. '+HELD);show(null);
 }
 /** The Locate button: a fix first; while one is shown, following on and off. */
 function locate(){
  const present=map.current;
  if(marker.current&&present&&fixed.current){
   if(watching.current){stopWatching();say(STOPPED);}
   else follow(present,fixed.current);
   return;
  }
  forgetView();removeMarker();used.current=true;
  if(!window.isSecureContext){say('Location requires a secure connection. You can still browse and pick coordinates.',true);return;}
  if(!navigator.geolocation){say('Location is unsupported. You can still browse and pick coordinates.',true);return;}
  onAsked();setLocating(true);say('Waiting for location permission…');const token=epoch.current.next();
  const finish=(text:string,failed=false)=>{if(!epoch.current.current(token))return false;epoch.current.next();clearTimeout(waiting);setLocating(false);say(text,failed);return true;};
  const waiting=setTimeout(()=>finish('Location timed out. Try again or pick coordinates.',true),10000);
  timer.current=waiting;
  navigator.geolocation.getCurrentPosition(position=>{
   if(!epoch.current.current(token))return;
   let fix:ReturnType<typeof locationFix>;try{fix=locationFix(position);}catch(error){finish((error as Error).message,true);return;}
   const current=map.current,outside=outsideCoverage(fix.point,isCountry,current?.getMaxBounds());
   if(finish(outside??fix.message,!!outside)){
    sensitive.current=true;removeMarker();
    if(current&&!outside){marker.current=locationMarker(current,fix.point,fix.accuracy);fixed.current=fix.point;setShown(true);current.flyTo({center:fix.point,zoom:14,duration:900});onShown();}
   }
  },error=>{finish(error.code===1?'Location permission denied. You can still browse and pick coordinates.':error.code===3?'Location timed out. Try again or pick coordinates.':'Location unavailable. You can still browse and pick coordinates.',true);},{enableHighAccuracy:false,timeout:8000,maximumAge:0});
 }
 return {message,locating,shown,following,problem,sensitive,marker,locate,clear,
  dismiss(){setProblem(false);},
  /** The map is going away, and the marker with it. The message stays. */
  detach};
}
