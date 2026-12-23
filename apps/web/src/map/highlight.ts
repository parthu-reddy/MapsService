import {useEffect,type RefObject} from 'react';
import type {LayerSpecification,Map as MapGL} from 'maplibre-gl';
import {prefersReducedMotion} from '@labouffe/ui';
import {HIGHLIGHT,type Selection} from './selection';

export const FADE_MS=160;
// A red over white reads on both styles, and neither style draws anything in it.
const MARK='#dc2448',EDGE_OF_MARK='#ffffff';

/** The selected feature drawn again above its own layer, as a line, an outline or a ring. Filtered by its public
 * reference rather than by feature-state: paint driven by state does not fade. All start invisible. */
export function highlightLayers(ref:string,sourceLayer:string):LayerSpecification[]{
 const own=['==',['get','feature_ref'],ref],of=(shape:string)=>['all',own,shape==='Point'?['==',['geometry-type'],'Point']:['!=',['geometry-type'],'Point']];
 const base={source:'basemap','source-layer':sourceLayer},still={duration:0,delay:0};
 return [
  {...base,id:HIGHLIGHT+'casing',type:'line',filter:of('Line'),layout:{'line-cap':'round','line-join':'round'},paint:{'line-color':EDGE_OF_MARK,'line-width':10,'line-opacity':0,'line-opacity-transition':still}},
  {...base,id:HIGHLIGHT+'line',type:'line',filter:of('Line'),layout:{'line-cap':'round','line-join':'round'},paint:{'line-color':MARK,'line-width':5,'line-opacity':0,'line-opacity-transition':still}},
  {...base,id:HIGHLIGHT+'point',type:'circle',filter:of('Point'),paint:{'circle-radius':13,'circle-color':MARK,'circle-opacity':0,'circle-opacity-transition':still,'circle-stroke-color':MARK,'circle-stroke-width':3,'circle-stroke-opacity':0,'circle-stroke-opacity-transition':still}},
 ] as LayerSpecification[];
}
const SHOWN:[string,'line-opacity'|'circle-opacity'|'circle-stroke-opacity',number][]=[['casing','line-opacity',1],['line','line-opacity',1],['point','circle-opacity',.25],['point','circle-stroke-opacity',1]];

/** Marks the selection on the map, and puts the mark back on a new style. */
export function useHighlight(map:MapGL|null,styled:RefObject<MapGL|null>,selection:Selection|null){
 useEffect(()=>{
  if(!map||!selection)return;
  // Faded in only once the layers have been drawn invisible, or there is nothing to fade from.
  const reveal=()=>{for(const [name,property,opacity] of SHOWN){const id=HIGHLIGHT+name;if(!map.getLayer(id))continue;
   map.setPaintProperty(id,(property+'-transition') as 'line-opacity-transition',{duration:prefersReducedMotion()?0:FADE_MS,delay:0});map.setPaintProperty(id,property,opacity);}};
  const install=()=>{
   if(styled.current!==map||map.getLayer(HIGHLIGHT+'line'))return;
   // Under the names, which stay readable.
   const names=map.getStyle().layers.find(layer=>layer.type==='symbol')?.id;
   for(const layer of highlightLayers(selection.ref,selection.layer))map.addLayer(layer,names);
   map.once('idle',reveal);
  };
  install();map.on('style.load',install);
  return ()=>{map.off('style.load',install);map.off('idle',reveal);
   // A map that has been taken down has no style left to clean.
   if(map.style)for(const layer of highlightLayers(selection.ref,selection.layer))if(map.getLayer(layer.id))map.removeLayer(layer.id);};
 },[map,styled,selection]);
}
