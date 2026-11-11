// Standalone MapLibre consumer; no app imports or internal application state.
// An optional owned fixture supplies documented private GeoJSON with its own
// trusted actor setup. It is not an identity/login implementation.
import {Map as PublicMap,NavigationControl,ScaleControl,AttributionControl} from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import './style.css';

document.querySelector('#app')!.innerHTML=`<header><p class="eyebrow">MAPSSERVICE · INDEPENDENT CLIENT</p><h1>A public map, anywhere.</h1><p>Self-authored synthetic region. Public data only.</p></header><main><aside aria-label="Map controls"><label>Style<select id="style" aria-label="Style"><option value="streets">Streets</option><option value="dark">Dark</option></select></label><label><input id="roads" type="checkbox" checked>Roads</label><label><input id="pois" type="checkbox" checked>Places of interest</label><form><label>Longitude<input id="longitude" value="77.596" inputmode="decimal"></label><label>Latitude<input id="latitude" value="12.974" inputmode="decimal"></label><label>Zoom<input id="zoom" type="number" min="0" max="22" value="14" step="any"></label><button>Show view</button></form><button id="home">Fixture view</button><button id="dense">Dense boundaries</button><button id="retry">Retry map</button><p role="status" aria-label="Map status">Loading public style…</p><p role="status" aria-label="Input status">Longitude first, then latitude.</p><p>Native detail ends at z14. Zooms 15–22 enlarge existing detail.</p><p>Terrain and imagery are unavailable without admitted data.</p></aside><section aria-label="Independent public map"><div id="map"></div><output aria-label="Map view" id="view"></output></section></main><details><summary>Rendered public features</summary><pre id="features"></pre><pre id="geometry" aria-label="Rendered public geometry"></pre></details>`;
const $=<T extends HTMLElement>(id:string)=>document.getElementById(id) as T;
const status=document.querySelector<HTMLElement>('[aria-label="Map status"]')!;
const message=document.querySelector<HTMLElement>('[aria-label="Input status"]')!;
let map:PublicMap|undefined, generation=0, dense=false, abort:AbortController|undefined;
let view={center:[77.596,12.974] as [number,number],zoom:14,bearing:0,pitch:0};
const privateControls=document.createElement('section');privateControls.hidden=true;
privateControls.innerHTML='<button id="private-refresh">Refresh private overlay</button><output aria-label="Private overlay state" id="private-state">Unavailable</output><output aria-label="Rendered private feature IDs" id="private-rendered">[]</output><output aria-label="Private overlay topology" id="private-topology">{}</output>';
document.querySelector('aside')!.append(privateControls);
let privateURL:URL|undefined,privateSequence=0,privateRequest:AbortController|undefined;
async function refreshPrivate(){
 if(!privateURL||!map)return;const current=map,token=generation,sequence=++privateSequence;
 privateRequest?.abort();const request=new AbortController();privateRequest=request;
 const started=performance.now(),run=crypto.randomUUID(),deadline=setTimeout(()=>request.abort(),6000);
 $('private-state').textContent='Loading';
 (current.getSource('private-overlay') as import('maplibre-gl').GeoJSONSource|undefined)?.setData({type:'FeatureCollection',features:[]});$('private-rendered').textContent='[]';
 try{
  const response=await fetch(privateURL,{signal:request.signal,credentials:'same-origin',cache:'no-store',redirect:'error'});
  if(!response.ok||response.headers.get('cache-control')!=='private, no-store')throw Error('Private overlay unavailable');
  if(!response.body)throw Error('Missing private overlay');
  const reader=response.body.getReader();let raw='',bytes=0;const decoder=new TextDecoder('utf-8',{fatal:true});
  try{for(;;){const part=await reader.read();if(part.done)break;bytes+=part.value.byteLength;if(bytes>1<<20)throw Error('Private overlay limit');raw+=decoder.decode(part.value,{stream:true});}raw+=decoder.decode();}catch(error){await reader.cancel();throw error;}finally{reader.releaseLock();}
  const data=JSON.parse(raw);if(data.type!=='FeatureCollection'||!Array.isArray(data.features)||data.features.length>2000)throw Error('Invalid private overlay');
  if(token!==generation||sequence!==privateSequence||map!==current||request.signal.aborted)return;
  const source=current.getSource('private-overlay') as import('maplibre-gl').GeoJSONSource|undefined;
  if(source)source.setData(data);else{current.addSource('private-overlay',{type:'geojson',data,promoteId:'id'});current.addLayer({id:'private-overlay',type:'fill',source:'private-overlay',paint:{'fill-color':'#bd3268','fill-opacity':.35}});}
  $('private-state').textContent=JSON.stringify(data.features.map((f:{id:string})=>f.id).sort());
 }catch{if(token===generation&&sequence===privateSequence){$('private-state').textContent='Unavailable';console.warn(JSON.stringify({operation:'independent_private_overlay',stage:'read',run_id:run,elapsed_ms:performance.now()-started,error_kind:request.signal.aborted?'cancelled_or_deadline':'unavailable_or_invalid'}));}}
 finally{clearTimeout(deadline);}
}
$('private-refresh').onclick=()=>void refreshPrivate();
function camera(){if(map){const c=map.getCenter();view={center:[c.wrap().lng,c.lat],zoom:map.getZoom(),bearing:map.getBearing(),pitch:map.getPitch()};}}
function filters(){if(!map)return;for(const id of ['roads','road-labels'])if(map.getLayer(id))map.setLayoutProperty(id,'visibility',$<HTMLInputElement>('roads').checked?'visible':'none');if(map.getLayer('pois'))map.setLayoutProperty('pois','visibility',$<HTMLInputElement>('pois').checked?'visible':'none');}
async function render(){
 const token=++generation;abort?.abort();privateRequest?.abort();++privateSequence;const request=new AbortController();abort=request;map?.remove();map=undefined;$('map').replaceChildren();status.textContent='Loading public style…';$('features').textContent='';$('geometry').textContent='';$('private-rendered').textContent='[]';$('private-state').textContent='Unavailable';$('private-topology').textContent='{}';
 const deadline=setTimeout(()=>request.abort(),15000);
 try{
  const response=await fetch(new URL('config.json',location.href),{signal:request.signal,credentials:'omit',redirect:'error'});if(!response.ok)throw Error('Public map configuration unavailable.');
  const config=await response.json();if(token!==generation)return;
  privateURL=undefined;privateControls.hidden=true;
  if(config.private_overlay_url!==undefined){
   const url=new URL(config.private_overlay_url,location.href);
   if(url.origin!==location.origin||url.pathname!=='/api/v1/areas/overlay/0/0/0'||url.search||url.hash||url.username||url.password)throw Error('Invalid private overlay URL');
   privateURL=url;privateControls.hidden=false;
  }
  document.querySelector('header p:last-child')!.textContent=privateURL?'Self-authored synthetic region with an owned private overlay fixture.':'Self-authored synthetic region. Public data only.';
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
  if(privateURL)current.once('load',()=>void refreshPrivate());
  current.on('error',()=>{if(token===generation){failed=true;status.textContent='A public map resource failed. Check the connection and retry map.';}});
  current.on('webglcontextlost',()=>{if(token===generation){lost=true;$('features').textContent='';$('geometry').textContent='';status.textContent='Map graphics were interrupted. Retry map to restore this view. Coordinate inputs are preserved.';}});
  current.on('webglcontextrestored',()=>{if(token===generation){lost=false;status.textContent='Restoring public map…';}});
  current.on('movestart',()=>{if(token===generation&&!lost&&!failed){status.textContent='Updating public view…';$('features').textContent='';$('geometry').textContent='';}});
  current.on('moveend',()=>{if(token===generation){camera();$('view').textContent=JSON.stringify(view);}});
  current.on('idle',()=>{if(token!==generation||lost||failed||!current.isStyleLoaded())return;camera();$('view').textContent=JSON.stringify(view);const rendered=current.queryRenderedFeatures();$('private-rendered').textContent=JSON.stringify([...new Set(rendered.filter(f=>f.layer.id==='private-overlay').map(f=>f.id))].sort());if(privateURL){const style=current.getStyle(),listeners=(current as unknown as {_listeners?:Record<string,unknown[]>})._listeners;$('private-topology').textContent=JSON.stringify({sources:Object.keys(style.sources).filter(id=>id==='private-overlay').length,layers:style.layers.filter(layer=>layer.id==='private-overlay').length,idle_listeners:listeners?.idle?.length??null,style_listeners:listeners?.['style.load']?.length??null});}const visible=rendered.filter(f=>f.source==='basemap'),geometry=visible.map(f=>({id:f.id,layer:f.layer.id,source_layer:f.sourceLayer,properties:f.properties,geometry:f.geometry,screen:f.geometry.type==='Point'?current.project(f.geometry.coordinates as [number,number]):undefined}));$('geometry').textContent=JSON.stringify(geometry);const rows:Record<string,string[]>={};for(const f of visible){const ref=f.properties.feature_ref;if(typeof ref==='string'){const layer=f.sourceLayer??'';(rows[layer]??=[]).push(ref);}}for(const k of Object.keys(rows))rows[k]=[...new Set(rows[k])].sort();$('features').textContent=JSON.stringify(rows,null,2);status.textContent=dense?'Dense map ready.':'Public map ready.';});
 }catch{if(token===generation)status.textContent='Map unavailable. WebGL graphics and public HTTPS resources are required. Check browser graphics support or use another supported browser, then retry map. Coordinate inputs are preserved.';}
 finally{clearTimeout(deadline);}
}
document.querySelector('form')!.onsubmit=e=>{e.preventDefault();const values=['longitude','latitude','zoom'].map(id=>$<HTMLInputElement>(id).value.trim());const [lon,lat,z]=values.map(Number);if(values.some(v=>!v)||![lon,lat,z].every(Number.isFinite)||Math.abs(lon)>180||Math.abs(lat)>85.051129||z<0||z>22){message.textContent='Use finite longitude −180–180, Mercator latitude −85.051129–85.051129 and zoom 0–22.';return;}view={...view,center:[lon,lat],zoom:z};map?.jumpTo({center:view.center,zoom:z});message.textContent='View requested. Effective zoom can reflect viewport constraints.';};
$('retry').onclick=()=>{camera();void render();};$('style').onchange=()=>{camera();void render();};for(const id of ['roads','pois'])$(id).onchange=filters;
function reset(next:boolean){dense=next;view={center:[77.596,12.974],zoom:14,bearing:0,pitch:0};for(const [id,value] of [['longitude','77.596'],['latitude','12.974'],['zoom','14']])$<HTMLInputElement>(id).value=value;void render();}
$('home').onclick=()=>reset(false);$('dense').onclick=()=>reset(true);void render();
