import type {StyleSpecification, TransformStyleFunction} from 'maplibre-gl';

// These IDs belong to this isolated preview, never to an incoming basemap.
const ownsSource=(id:string)=>id==='canonical-area'||id.startsWith('editor-probe-');
export const preserveEditorOverlays:TransformStyleFunction=(previous,next)=>{
  if(!previous)return next;
  const retained=Object.fromEntries(Object.entries(previous.sources).filter(([id])=>ownsSource(id)));
  const overlays=previous.layers.filter(layer=>'source' in layer&&typeof layer.source==='string'&&ownsSource(layer.source));
  const overlayIds=new Set(overlays.map(layer=>layer.id));
  return {...next,sources:{...next.sources,...retained},layers:[...next.layers.filter(layer=>!overlayIds.has(layer.id)),...overlays]} as StyleSpecification;
};
