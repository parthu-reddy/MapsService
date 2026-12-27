import {useEffect,useRef,useState,type RefObject} from 'react';
import type {Map as MapGL} from 'maplibre-gl';
import {madeRoom} from './camera';
import {askForFix,fixReader,headingOf,LocationProblem,outsideCoverage,type Fix} from './location';
import {locationMarker} from './location-marker';
import {forgetView} from './view-state';
import {COPY,LABEL} from '../shell/copy';

const HELD=LABEL.viewSharingIsPaused;
const STOPPED='Following stopped. Your location stays shown in this tab. '+HELD;
const REVOKED=COPY.location.revoked;
/** How far, in screen pixels, another camera move may leave the fix from the middle before following ends. */
const LET_GO=40;

/** A location fix, asked for only by a press: the Locate button or a directions stop (`once`); asked again while one is shown, it follows the device.
 * `sensitive` stays true after a fix, so that the camera is never remembered or shared again in this tab. Coordinates
 * live only in the marker and the camera. */
export function useLocation({map,isCountry,onAsked,onShown}:{map:RefObject<MapGL|null>;isCountry:boolean;onAsked:()=>void;onShown:()=>void}){
 const [message,setMessage]=useState(LABEL.yourLocationIsUsed),[locating,setLocating]=useState(false);
 // `problem` is a request that failed: its message is then seen, and not only read out.
 const [shown,setShown]=useState(false),[following,setFollowing]=useState(false),[problem,setProblem]=useState(false),[retryable,setRetryable]=useState(false);
 const asking=useRef<AbortController|null>(null),marker=useRef<ReturnType<typeof locationMarker>|null>(null),sensitive=useRef(false);
 // `fixed` is where the marker is: what following starts from.
 const revoked=useRef<(()=>void)|null>(null),used=useRef(false),watching=useRef<(()=>void)|null>(null),fixed=useRef<[number,number]|null>(null);
 function say(text:string,failed=false,retry=false){setMessage(text);setProblem(failed);setRetryable(retry);}
 function stopWatching(){watching.current?.();watching.current=null;setFollowing(false);}
 function removeMarker(){stopWatching();marker.current?.remove();marker.current=null;setShown(false);}
 function detach(){asking.current?.abort();removeMarker();setLocating(false);}
 function clear(text=COPY.location.cleared,failed=false){detach();say(text,failed);}
 useEffect(()=>{
  let disposed=false,permission:PermissionStatus|undefined;
  const changed=()=>{if(permission?.state!=='denied')return;clear(REVOKED,used.current);revoked.current?.();};
  void navigator.permissions?.query({name:'geolocation'}).then(value=>{if(!disposed){permission=value;permission.addEventListener('change',changed);}}).catch(()=>{});
  return ()=>{disposed=true;permission?.removeEventListener('change',changed);asking.current?.abort();watching.current?.();};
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
  const read=fixReader(),id=navigator.geolocation.watchPosition(position=>{
   if(!live)return;
   // A poor update is passed over: the last good fix stays.
   let fix:Fix;try{fix=read(position);}catch{return;}
   const outside=outsideCoverage(fix.point,isCountry,current.getMaxBounds());
   if(outside){removeMarker();say(outside,true);return;}
   at=fixed.current=fix.point;marker.current?.move(at,fix.accuracy);show(headingOf(position.coords.heading));
  // A watch goes on after a lost signal, so only a refusal ends following.
  },error=>{if(live&&error.code===1)clear(REVOKED,true);},{enableHighAccuracy:false,maximumAge:0});
  watching.current=()=>{live=false;navigator.geolocation.clearWatch(id);current.off('dragstart',stopped);current.off('moveend',moved);};
  setFollowing(true);say('Following your location. '+HELD);show(null);
 }
 /** One fix, the same way for the Locate button and a directions stop. After it the tab is sensitive. */
 async function ask(signal:AbortSignal):Promise<Fix>{
  forgetView();used.current=true;
  if(!window.isSecureContext)throw new LocationProblem(COPY.location.insecure,false);
  if(!navigator.geolocation)throw new LocationProblem(COPY.location.unsupported,false);
  onAsked();say(COPY.location.waiting);
  const fix=await askForFix(signal);
  signal.throwIfAborted();sensitive.current=true;
  const outside=outsideCoverage(fix.point,isCountry,map.current?.getMaxBounds());
  if(outside)throw new LocationProblem(outside,false);
  return fix;
 }
 /** The Locate button: a fix first; while one is shown, following on and off. */
 async function locate(){
  const present=map.current;
  if(marker.current&&present&&fixed.current){
   if(watching.current){stopWatching();say(STOPPED);}
   else follow(present,fixed.current);
   return;
  }
  removeMarker();asking.current?.abort();const mine=asking.current=new AbortController();setLocating(true);
  let fix:Fix;
  try{fix=await ask(mine.signal);}
  catch(error){
   // What stopped this request has said its own message.
   if(!mine.signal.aborted){setLocating(false);say((error as Error).message,true,error instanceof LocationProblem&&error.retry);}
   return;
  }
  const current=map.current;setLocating(false);say(fix.message);
  if(current){marker.current=locationMarker(current,fix.point,fix.accuracy);fixed.current=fix.point;setShown(true);current.flyTo({center:fix.point,zoom:14,duration:900});onShown();}
 }
 /** One fix for a directions stop, asked for by a press. Nothing is drawn or followed: the caller keeps the point and ends the
  * wait with `signal`. A problem is said in the caller's own place, so it raises no toast here. */
 async function once(signal:AbortSignal):Promise<[number,number]>{
  try{const {point}=await ask(signal);say('Your location is a stop in this tab. '+HELD);return point;}
  catch(error){say(signal.aborted?LABEL.yourLocationIsUsed:(error as Error).message);throw error;}
 }
 /** The first fix of a trip, asked for by the press on Start. The trip then has the only watch and draws the car itself. */
 async function forTrip(signal:AbortSignal):Promise<Fix>{
  detach();
  try{const fix=await ask(signal);say(COPY.location.trip+' '+HELD);return fix;}
  catch(error){say(signal.aborted?LABEL.yourLocationIsUsed:(error as Error).message);throw error;}
 }
 /** Where the visitor is, while they show it on the map. */
 const at=()=>marker.current?fixed.current:null;
 return {at,message,locating,shown,following,problem,retryable,sensitive,marker,locate,once,forTrip,clear,
  /** Called when the visitor turns location off for the site. A running trip sets it. */
  revoked,
  dismiss(){setProblem(false);},
  /** The map is going away, and the marker with it. The message stays. */
  detach};
}
