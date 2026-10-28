// Standalone consumer: only MapLibre and documented public HTTP URLs. No app API,
// session, resource loader, generated types or internal application state.
import {Map as PublicMap,NavigationControl,ScaleControl,AttributionControl} from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import './style.css';

document.querySelector('#app')!.innerHTML=`<header><p class="eyebrow">MAPSSERVICE · INDEPENDENT CLIENT</p><h1>A public map, anywhere.</h1><p>Self-authored synthetic region. Public data only.</p></header><main><aside aria-label="Map controls"><label>Style<select id="style" aria-label="Style"><option value="streets">Streets</option><option value="dark">Dark</option></select></label><label><input id="roads" type="checkbox" checked>Roads</label><label><input id="pois" type="checkbox" checked>Places of interest</label><form><label>Longitude<input id="longitude" value="77.596" inputmode="decimal"></label><label>Latitude<input id="latitude" value="12.974" inputmode="decimal"></label><label>Zoom<input id="zoom" type="number" min="0" max="22" value="14" step="any"></label><button>Show view</button></form><button id="home">Fixture view</button><button id="dense">Dense boundaries</button><button id="retry">Retry map</button><p role="status" aria-label="Map status">Loading public style…</p><p role="status" aria-label="Input status">Longitude first, then latitude.</p><p>Native detail ends at z14. Zooms 15–22 enlarge existing detail.</p><p>Terrain and imagery are unavailable without admitted data.</p></aside><section aria-label="Independent public map"><div id="map"></div><output aria-label="Map view" id="view"></output></section></main><details><summary>Rendered public features</summary><pre id="features"></pre><pre id="geometry" aria-label="Rendered public geometry"></pre></details>`;
const $=<T extends HTMLElement>(id:string)=>document.getElementById(id) as T;
const status=document.querySelector<HTMLElement>('[aria-label="Map status"]')!;
const message=document.querySelector<HTMLElement>('[aria-label="Input status"]')!;
let map:PublicMap|undefined, generation=0, dense=false, abort:AbortController|undefined;
let view={center:[77.596,12.974] as [number,number],zoom:14,bearing:0,pitch:0};
function camera(){if(map){const c=map.getCenter();view={center:[c.wrap().lng,c.lat],zoom:map.getZoom(),bearing:map.getBearing(),pitch:map.getPitch()};}}
function filters(){if(!map)return;for(const id of ['roads','road-labels'])if(map.getLayer(id))map.setLayoutProperty(id,'visibility',$<HTMLInputElement>('roads').checked?'visible':'none');if(map.getLayer('pois'))map.setLayoutProperty('pois','visibility',$<HTMLInputElement>('pois').checked?'visible':'none');}
async function render(){
 const token=++generation;abort?.abort();const request=new AbortController();abort=request;map?.remove();map=undefined;$('map').replaceChildren();status.textContent='Loading public style…';$('features').textContent='';$('geometry').textContent='';
 const deadline=setTimeout(()=>request.abort(),15000);
 try{
  const response=await fetch(new URL('config.json',location.href),{signal:request.signal,credentials:'omit',redirect:'error'});if(!response.ok)throw Error('Public map configuration unavailable.');
  const config=await response.json();if(token!==generation)return;
  const style=new URL(config.styles[$<HTMLSelectElement>('style').value]);
  const tilejson=new URL(dense?config.dense_tilejson:config.tilejson);
  if(style.protocol!=='https:'||tilejson.protocol!=='https:'||style.origin!==tilejson.origin||[style,tilejson].some(u=>u.username||u.password||u.search||u.hash))throw Error('Use trusted public HTTPS URLs.');
  const publicOrigin=style.origin;
  // Dense mode changes only the public source URL; every style layer is retained.
  let configured:string|object=style.href;
  if(dense){const r=await fetch(style,{signal:request.signal,credentials:'omit',redirect:'error'});if(!r.ok)throw Error('Public style unavailable.');const s=await r.json();s.sources.basemap.url=tilejson.href;configured=s;}
  if(token!==generation)return;
  const current=new PublicMap({container:'map',style:configured as string,center:view.center,zoom:view.zoom,bearing:view.bearing,pitch:view.pitch,minZoom:0,maxZoom:22,maxPitch:60,attributionControl:false,localIdeographFontFamily:false,maxTileCacheSize:64,maxTileCacheZoomLevels:3,cancelPendingTileRequestsWhileZooming:true,
   transformRequest:raw=>{const u=new URL(raw,location.href);if(u.origin!==publicOrigin||u.username||u.password||u.search||u.hash)throw Error('Unapproved public resource.');return {url:u.href,credentials:'omit' as never};}});
  map=current;current.addControl(new NavigationControl({visualizePitch:true}));current.addControl(new ScaleControl());current.addControl(new AttributionControl({compact:false}));
  let lost=false,failed=false;
  current.on('style.load',filters);
  current.on('error',()=>{if(token===generation){failed=true;status.textContent='A public map resource failed. Check the connection and retry map.';}});
  current.on('webglcontextlost',()=>{if(token===generation){lost=true;$('features').textContent='';$('geometry').textContent='';status.textContent='Map graphics were interrupted. Retry map to restore this view. Coordinate inputs are preserved.';}});
  current.on('webglcontextrestored',()=>{if(token===generation){lost=false;status.textContent='Restoring public map…';}});
  current.on('movestart',()=>{if(token===generation&&!lost&&!failed){status.textContent='Updating public view…';$('features').textContent='';$('geometry').textContent='';}});
  current.on('moveend',()=>{if(token===generation){camera();$('view').textContent=JSON.stringify(view);}});
  current.on('idle',()=>{if(token!==generation||lost||failed||!current.isStyleLoaded())return;camera();$('view').textContent=JSON.stringify(view);const visible=current.queryRenderedFeatures(),geometry=visible.map(f=>({id:f.id,layer:f.layer.id,source_layer:f.sourceLayer,properties:f.properties,geometry:f.geometry,screen:f.geometry.type==='Point'?current.project(f.geometry.coordinates as [number,number]):undefined}));$('geometry').textContent=JSON.stringify(geometry);const rows:Record<string,string[]>={};for(const f of visible){const ref=f.properties.feature_ref;if(typeof ref==='string'){const layer=f.sourceLayer??'';(rows[layer]??=[]).push(ref);}}for(const k of Object.keys(rows))rows[k]=[...new Set(rows[k])].sort();$('features').textContent=JSON.stringify(rows,null,2);status.textContent=dense?'Dense map ready.':'Public map ready.';});
 }catch{if(token===generation)status.textContent='Map unavailable. WebGL graphics and public HTTPS resources are required. Check browser graphics support or use another supported browser, then retry map. Coordinate inputs are preserved.';}
 finally{clearTimeout(deadline);}
}
document.querySelector('form')!.onsubmit=e=>{e.preventDefault();const values=['longitude','latitude','zoom'].map(id=>$<HTMLInputElement>(id).value.trim());const [lon,lat,z]=values.map(Number);if(values.some(v=>!v)||![lon,lat,z].every(Number.isFinite)||Math.abs(lon)>180||Math.abs(lat)>85.051129||z<0||z>22){message.textContent='Use finite longitude −180–180, Mercator latitude −85.051129–85.051129 and zoom 0–22.';return;}view={...view,center:[lon,lat],zoom:z};map?.jumpTo({center:view.center,zoom:z});message.textContent='View requested. Effective zoom can reflect viewport constraints.';};
$('retry').onclick=()=>{camera();void render();};$('style').onchange=()=>{camera();void render();};for(const id of ['roads','pois'])$(id).onchange=filters;
function reset(next:boolean){dense=next;view={center:[77.596,12.974],zoom:14,bearing:0,pitch:0};for(const [id,value] of [['longitude','77.596'],['latitude','12.974'],['zoom','14']])$<HTMLInputElement>(id).value=value;void render();}
$('home').onclick=()=>reset(false);$('dense').onclick=()=>reset(true);void render();
