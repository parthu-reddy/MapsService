import {AttributionControl,type Map as MapGL} from 'maplibre-gl';

/** The short name of the sources behind the map. OpenStreetMap is claimed only where the full text names it, so the
 * synthetic fixture never passes for it. */
export const creditLabel=(full:string)=>full.includes('OpenStreetMap')&&!full.includes('synthetic')?'© OpenStreetMap'+(full.includes('Overture')?' · Overture':''):'Map data';
/** MapLibre's own attribution, which collects each source's required text, folded behind that short name. */
export function creditControl(map:MapGL){
 map.addControl(new AttributionControl({compact:true}));
 const box=map.getContainer().querySelector<HTMLDetailsElement>('.maplibregl-ctrl-attrib')!;
 const button=box.querySelector('summary')!,full=box.querySelector('.maplibregl-ctrl-attrib-inner')!;
 const name=document.createElement('span');button.append(name);
 // MapLibre opens it by itself until the first drag; here only the visitor opens it.
 let asked=false;
 const fold=()=>{box.classList.remove('maplibregl-compact-show');box.open=false;};
 const settle=()=>{
  const label=creditLabel(full.textContent??'');
  if(name.textContent!==label){name.textContent=label;button.setAttribute('aria-label',label+', full attribution');button.removeAttribute('title');}
  if(!asked)fold();
 };
 button.addEventListener('click',()=>{asked=true;});
 map.on('styledata',settle);map.on('sourcedata',settle);map.on('resize',settle);map.on('drag',fold);
 settle();
}
/** A phone has no room for a standing scale: it shows for a moment after a zoom (shell.css decides where that applies). */
export function scaleAfterZoom(map:MapGL){
 let timer:ReturnType<typeof setTimeout>|undefined;
 map.on('zoomend',()=>{map.getContainer().classList.add('scale-shown');clearTimeout(timer);timer=setTimeout(()=>map.getContainer().classList.remove('scale-shown'),3000);});
 map.once('remove',()=>clearTimeout(timer));
}
