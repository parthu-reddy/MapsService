import {useEffect,useRef,useState,type RefObject} from 'react';
import {addProtocol,LngLat,Map as MapGL,ScaleControl,type RequestParameters,type StyleSpecification} from 'maplibre-gl';
import {countryStyle} from '../countryStyle';
import {VerifiedAssets,loadVerified} from '../map-assets/load';
import type {CountryMap} from './country';
import {creditControl,scaleAfterZoom} from './credit';
import {madeRoom,viewOf} from './camera';
import {uncovered} from './uncover';
import {approvedResource,mapRelease,type MapSource} from './map-release';
import {INDIA,RequestEpoch,type MapScope,type Theme} from './model';
import {observeMapResources} from './resource-observer';
import type {useCamera} from './useCamera';
import type {useLocation} from './useLocation';
import type {useMapGestures} from './useMapGestures';
import type {useMapStyle} from './useMapStyle';
import type {useSelection} from './useSelection';

addProtocol('verified',loadVerified);

/** Builds the map, wires its events to the other hooks and takes it down. The map is rebuilt for another source,
 * coverage and on Retry, and only restyled for another theme; its events call the functions of the render that built
 * it, which read refs only. */
export function useMapInstance({map,container,source,scope,fitCountry,style,camera,selection,place,gestures}:{
 map:RefObject<MapGL|null>;container:RefObject<HTMLDivElement|null>;source:MapSource;scope:MapScope;fitCountry:RefObject<boolean>;
 style:ReturnType<typeof useMapStyle>;camera:ReturnType<typeof useCamera>;selection:ReturnType<typeof useSelection>;
 place:ReturnType<typeof useLocation>;gestures:ReturnType<typeof useMapGestures>}){
 const {releaseURL,release,countryURL,terrainURL,isCountry,assets}=source,{theme}=style;
 const [instance,setInstance]=useState<MapGL|null>(null),[country,setCountry]=useState<CountryMap|null>(null);
 const [status,setStatus]=useState('Checking public map resources…'),[ready,setReady]=useState(false),[failed,setFailed]=useState(false),[attempt,setAttempt]=useState(0);
 const epoch=useRef(new RequestEpoch()),chosen=useRef(theme);chosen.current=theme;
 // The living map's own way to another theme; it answers false where only a new map will do.
 const restyle=useRef<((next:Theme)=>boolean)|null>(null),building=useRef(theme);
 useEffect(()=>{
  const token=epoch.current.next(),abort=new AbortController(),live=()=>epoch.current.current(token);let m:MapGL|undefined,verified:VerifiedAssets|undefined,broken=false;
  // What the visitor must act on: the status is then shown, with Retry, and not only read out.
  const fail=(message:string)=>{setReady(false);setFailed(true);setStatus(message);};
  building.current=theme;
  // No release to build from: the shell shows that itself.
  if(!releaseURL&&!release&&!countryURL)return;
  selection.mapReplaced();setReady(false);setFailed(false);setStatus('Checking public map resources…');camera.setShare('');
  void(async()=>{
   try{
    const from=await mapRelease(source,abort.signal,setCountry);if(!live())return;
    const {regionalBounds}=from;
    selection.release.current=from.revision;
    const v=camera.viewRef.current;
    const unavailable=()=>{if(live()){broken=true;verified?.mapLoad('resources_unavailable');fail('Map resources could not be loaded. Check the release and retry.');}};
    const checked=verified=new VerifiedAssets(from.assets,unavailable,from.inSet);
    let mapStyle:string|StyleSpecification=from.assetPrefix+'styles/'+theme+'.json';
    if(isCountry)mapStyle=countryStyle(JSON.parse(new TextDecoder().decode(await checked.bytes('styles/'+theme+'.json',abort.signal))));
    if(!live())return;
    style.styleReplaced();
    // A regional source limits supported centre coordinates. Requiring the
    // entire viewport to fit its footprint shifts valid edge selections away
    // from their own source geometry, even when fitBounds requests its centre.
    const centerBounds=!isCountry&&release?.pin?.synthetic===false?regionalBounds:undefined;
    try{m=new MapGL({container:container.current!,trackResize:true,style:mapStyle,center:[v.lon,v.lat],zoom:v.zoom,bearing:v.bearing,pitch:v.pitch,minZoom:regionalBounds?8:0,maxZoom:22,maxBounds:regionalBounds,maxPitch:60,attributionControl:false,localIdeographFontFamily:false,
     transformConstrain:centerBounds?(p,z)=>({center:new LngLat(Math.max(centerBounds[0][0],Math.min(centerBounds[1][0],p.lng)),Math.max(centerBounds[0][1],Math.min(centerBounds[1][1],p.lat))),zoom:Math.max(8,Math.min(22,z))}):undefined,
     // MapLibre 6.15's declaration omits Fetch's valid "omit" value. Keep it
     // at runtime so same-origin public maps also send no account cookies.
     transformRequest:raw=>{const url=approvedResource(raw,from);return {url:checked.owns(url)?checked.url(url):url,credentials:'omit'} as unknown as RequestParameters;}});}catch{checked.mapLoad('graphics_unavailable');throw Error('Map graphics are unavailable. Search, directions and coordinate forms remain available. Retry map after graphics support returns.');}
    const current=m;
    current.once('load',()=>{if(live()&&!broken)checked.mapLoad(null);});
    observeMapResources(current,'workspace');map.current=current;setInstance(current);current.addControl(new ScaleControl({unit:'metric'}));scaleAfterZoom(current);creditControl(current);
    current.getCanvas().setAttribute('aria-label','Interactive public map');current.getCanvas().setAttribute('aria-describedby','map-keyboard-help');
    if(isCountry&&fitCountry.current){fitCountry.current=false;current.once('load',()=>{if(live())current.fitBounds(INDIA,{padding:35,duration:0});});}
    let interactive=false,graphicsLost=false,refreshStates=true,switching=false,pending:AbortController|undefined;
    restyle.current=next=>{
     if(broken||graphicsLost)return false;
     pending?.abort();const own=pending=new AbortController();
     switching=true;interactive=false;setReady(false);setStatus('Updating map view…');
     void(async()=>{
      try{
       const input=JSON.parse(new TextDecoder().decode(await checked.bytes('styles/'+next+'.json',AbortSignal.any([abort.signal,own.signal]))));
       if(!live()||own.signal.aborted||broken)return;
       style.styleReplaced();style.styled.current=null;switching=false;refreshStates=true;
       // A full replacement, because only that fires style.load, on which the overlays put themselves back.
       current.setStyle(isCountry?countryStyle(input):input,{diff:false});
      }catch{if(live()&&!own.signal.aborted)unavailable();}
     })();
     return true;
    };
    current.on('style.load',()=>{if(live())style.styleLoaded(current);});
    current.on('error',event=>{if('sourceId' in event&&typeof event.sourceId==='string'&&event.sourceId.startsWith('maps-elevation'))return;unavailable();});
    current.on('webglcontextlost',()=>{if(live()){graphicsLost=true;interactive=false;fail('Map graphics were interrupted. Forms and results are retained. Restore graphics or Retry map.');}});
    current.on('webglcontextrestored',()=>{if(live()){graphicsLost=false;setFailed(false);setStatus('Restoring map graphics…');}});
    current.on('idle',()=>{
     if(!live()||broken||graphicsLost||switching)return;
     interactive=true;camera.setView(viewOf(current,chosen.current));setReady(true);setStatus((chosen.current==='dark'?'Dark':'Streets')+' map ready.');
     if(refreshStates&&current.getSource('basemap')){refreshStates=false;style.readStates(current);}
     selection.restore(current);
    });
    current.on('movestart',event=>{if(live()&&!madeRoom(event)){interactive=false;setReady(false);setStatus('Updating map view…');if(!uncovered(event))selection.moved();}});
    current.on('moveend',event=>{if(!live())return;refreshStates=true;const view=viewOf(current,chosen.current);if(madeRoom(event))camera.shiftView(view);else{camera.setView(view);camera.setShare('');}});
    current.on('click',event=>{if(live())gestures.press(current,event,interactive);});
    // Permission is requested only by the Locate button, and a position is watched only while it follows.
   }catch(error){if(live()&&!abort.signal.aborted)fail(error instanceof Error?error.message:'Map unavailable. Retry map.');}
  })();
  return ()=>{epoch.current.next();abort.abort();restyle.current=null;place.detach();m?.remove();verified?.close();map.current=null;style.styled.current=null;setInstance(null);};
 },[releaseURL,release,countryURL,scope,attempt,terrainURL,assets]);
 // A map still being built, a failed one or one without graphics is built again in the chosen theme.
 useEffect(()=>{if(restyle.current?!restyle.current(theme):building.current!==theme)setAttempt(n=>n+1);},[theme]);
 return {instance,country,status,failed,ready,retry:()=>setAttempt(n=>n+1)};
}
