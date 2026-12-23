import {useEffect,useRef,useState,type RefObject} from 'react';
import {Marker,type Map as MapGL} from 'maplibre-gl';
import {locationFix,outsideCoverage} from './location';
import {RequestEpoch} from './model';
import {forgetView} from './view-state';

/** One location fix, asked for only by the Locate button. `sensitive` stays true after a fix, so that the camera is never
 * remembered or shared again in this tab. */
export function useLocation({map,isCountry,onAsked,onShown}:{map:RefObject<MapGL|null>;isCountry:boolean;onAsked:()=>void;onShown:()=>void}){
 const [message,setMessage]=useState('Your location is used only when you choose Locate me.'),[locating,setLocating]=useState(false);
 const timer=useRef<ReturnType<typeof setTimeout>|undefined>(undefined),epoch=useRef(new RequestEpoch()),marker=useRef<Marker|null>(null),sensitive=useRef(false);
 function removeMarker(){marker.current?.remove();marker.current=null;}
 function detach(){epoch.current.next();clearTimeout(timer.current);removeMarker();setLocating(false);}
 function clear(text='Location cleared. You can browse and pick coordinates; sharing stays paused after a location fix.'){detach();setMessage(text);}
 useEffect(()=>{
  let disposed=false,permission:PermissionStatus|undefined;
  const changed=()=>{if(permission?.state==='denied')clear('Location permission denied or revoked. Location cleared; pick coordinates to continue.');};
  void navigator.permissions?.query({name:'geolocation'}).then(value=>{if(!disposed){permission=value;permission.addEventListener('change',changed);}}).catch(()=>{});
  return ()=>{disposed=true;permission?.removeEventListener('change',changed);};
 },[]);
 function locate(){forgetView();removeMarker();
  if(!window.isSecureContext){setMessage('Location requires a secure connection. You can still browse and pick coordinates.');return;}
  if(!navigator.geolocation){setMessage('Location is unsupported. You can still browse and pick coordinates.');return;}
  onAsked();setLocating(true);setMessage('Waiting for location permission…');const token=epoch.current.next();
  const finish=(text:string)=>{if(!epoch.current.current(token))return false;epoch.current.next();clearTimeout(waiting);setLocating(false);setMessage(text);return true;};
  const waiting=setTimeout(()=>finish('Location timed out. Try again or pick coordinates.'),10000);
  timer.current=waiting;
  navigator.geolocation.getCurrentPosition(position=>{
   if(!epoch.current.current(token))return;
   let fix:ReturnType<typeof locationFix>;try{fix=locationFix(position);}catch(error){finish((error as Error).message);return;}
   const current=map.current,outside=outsideCoverage(fix.point,isCountry,current?.getMaxBounds());
   if(finish(outside??fix.message)){sensitive.current=true;marker.current?.remove();if(current&&!outside){marker.current=new Marker({color:'#156a69'}).setLngLat(fix.point).addTo(current);current.jumpTo({center:fix.point,zoom:14});onShown();}}
  },error=>{finish(error.code===1?'Location permission denied. You can still browse and pick coordinates.':error.code===3?'Location timed out. Try again or pick coordinates.':'Location unavailable. You can still browse and pick coordinates.');},{enableHighAccuracy:false,timeout:8000,maximumAge:0});
 }
 return {message,locating,sensitive,marker,locate,clear,
  /** The map is going away, and the marker with it. The message stays. */
  detach,
  /** A fix that arrives after this is ignored. The marker stays. */
  interrupt(){epoch.current.next();setLocating(false);}};
}
