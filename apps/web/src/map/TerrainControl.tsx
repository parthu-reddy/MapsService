import {useEffect,useRef,useState} from 'react';
import {Switch} from '@labouffe/ui';
import type {Map as MapGL} from 'maplibre-gl';
import {loadTerrain,terrainIdentity,terrainSource,type TerrainCapabilities} from './terrain';
import {LABEL} from '../shell/copy';

const SOURCE='maps-elevation',SHADE_SOURCE='maps-elevation-shade',SHADE='maps-elevation-hillshade';
export function TerrainControl({map,url}:{map:MapGL|null;url?:string}){
 const [cap,setCap]=useState<TerrainCapabilities|null>(null),[terrain,setTerrain]=useState(false),[shade,setShade]=useState(false),[attempt,setAttempt]=useState(0),[message,setMessage]=useState(url?LABEL.checkingElevationAvailability:LABEL.elevationDataHasNot);
 const [display,setDisplay]=useState(LABEL.noElevationOverlaySelected);
 const epoch=useRef(0),drawRef=useRef(()=>{}),identity=useRef('');
 const latest=useRef({cap,terrain,shade});latest.current={cap,terrain,shade};
 function remove(m:MapGL){try{if(m.getTerrain())m.setTerrain(null);if(m.getLayer(SHADE))m.removeLayer(SHADE);if(m.getSource(SHADE_SOURCE))m.removeSource(SHADE_SOURCE);if(m.getSource(SOURCE))m.removeSource(SOURCE);}catch{/* A disposed map has no visible elevation. */}}
 useEffect(()=>{
  const token=++epoch.current,abort=new AbortController();let running=false;
  if(!url){identity.current='';setCap(null);setTerrain(false);setShade(false);setMessage(LABEL.elevationDataHasNot);return()=>{epoch.current++;};}
  const check=async()=>{
   if(running||document.visibilityState==='hidden')return;running=true;
   try{const next=await loadTerrain(url,location.origin,abort.signal);if(token!==epoch.current||abort.signal.aborted)return;
    const nextIdentity=terrainIdentity(next);
    if(identity.current&&nextIdentity!==identity.current)throw Error(LABEL.elevationReleaseChangedCheck);
    identity.current=nextIdentity;setCap(next);setMessage(LABEL.elevationAvailableSelectTerrain);
   }catch(error){if(token===epoch.current&&!abort.signal.aborted){latest.current={cap:null,terrain:false,shade:false};if(map)remove(map);setCap(null);setTerrain(false);setShade(false);setMessage(error instanceof Error&&error.message===LABEL.elevationReleaseChangedCheck?error.message:LABEL.elevationIsUnavailableStreets);}}
   finally{running=false;}
  };
  void check();const timer=setInterval(()=>void check(),5000);
  return()=>{epoch.current++;abort.abort();clearInterval(timer);};
 },[url,attempt,map]);
 useEffect(()=>{
  if(!map)return;
  let disposed=false;
  const draw=()=>{
   if(disposed||!map.isStyleLoaded())return;
   const current=latest.current;
   if(!current.cap||!current.terrain&&!current.shade){remove(map);setDisplay(LABEL.noElevationOverlaySelected);return;}
   try{
    if(current.terrain&&!map.getSource(SOURCE))map.addSource(SOURCE,terrainSource(current.cap));
    if(current.shade&&!map.getSource(SHADE_SOURCE))map.addSource(SHADE_SOURCE,terrainSource(current.cap));
    if(current.shade&&!map.getLayer(SHADE)){
     const before=map.getStyle().layers.find(l=>l.type==='symbol')?.id;
     map.addLayer({id:SHADE,type:'hillshade',source:SHADE_SOURCE,paint:{'hillshade-exaggeration':.5}},before);
    }else if(!current.shade&&map.getLayer(SHADE))map.removeLayer(SHADE);
    const active=map.getTerrain();if(current.terrain&&!active)map.setTerrain({source:SOURCE,exaggeration:1});else if(!current.terrain&&active)map.setTerrain(null);
    const loaded=(!current.terrain||map.isSourceLoaded(SOURCE))&&(!current.shade||map.isSourceLoaded(SHADE_SOURCE))&&map.areTilesLoaded();
    setDisplay(loaded?(current.terrain?(current.shade?LABEL.terrainAndHillshadeShown:LABEL.terrainShown):LABEL.hillshadeShown):LABEL.loadingElevation);
   }catch{remove(map);setTerrain(false);setShade(false);setMessage(LABEL.elevationCouldNotBe);}
  };
  const failed=(event:unknown)=>{if(typeof event!=='object'||event===null||!('sourceId' in event)||event.sourceId!==SOURCE&&event.sourceId!==SHADE_SOURCE)return;latest.current={cap:null,terrain:false,shade:false};remove(map);setCap(null);setTerrain(false);setShade(false);setMessage(LABEL.elevationCouldNotBeLoaded);};
  drawRef.current=draw;map.on('style.load',draw);map.on('idle',draw);map.on('error',failed);draw();
  return()=>{disposed=true;map.off('style.load',draw);map.off('idle',draw);map.off('error',failed);remove(map);};
 },[map]);
 useEffect(()=>{drawRef.current();},[cap,terrain,shade]);
 return <fieldset><legend>{LABEL.elevation}</legend><Switch label={LABEL.terrain} checked={terrain} disabled={!cap} onChange={setTerrain}>{LABEL.terrain}</Switch><Switch label={LABEL.hillshade} checked={shade} disabled={!cap} onChange={setShade}>{LABEL.hillshade}</Switch><p role="status" aria-label={LABEL.elevationStatus}>{message}</p><p role="status" aria-label={LABEL.elevationDisplay}>{display}</p>{url&&<button onClick={()=>{identity.current='';setAttempt(n=>n+1);}}>{LABEL.checkElevation}</button>}{cap&&<><p aria-label={LABEL.elevationSource}>{cap.metadata.source} · {cap.metadata.source_date} · {cap.metadata.height_model==='surface'?LABEL.surfaceModelIncludingVegetation:cap.metadata.height_model==='synthetic'?LABEL.ownedSyntheticElevationFixture:LABEL.bareEarthModel} · {cap.metadata.vertical_datum}</p><p aria-label={LABEL.elevationPrecision}>Source spacing: {cap.metadata.resolution_m} m. Native elevation detail ends at z{cap.maxzoom}; higher map zoom enlarges existing samples. Encoding step 0.1 m describes byte quantization; source accuracy is unverified.</p><p aria-label={LABEL.elevationAttribution}>{cap.metadata.attribution}</p></>}</fieldset>;
}
