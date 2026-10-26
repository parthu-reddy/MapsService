// @ts-ignore Local pinned vendor ESM; declarations come from the locked package.
import * as runtime from './vendor/maplibre-gl.mjs';
import type * as maplibregl from 'maplibre-gl';
import type {} from 'geojson';
const lib=runtime as typeof maplibregl;
const status=document.getElementById('map-status')!;
const output=document.getElementById('view-state')!;
const select=document.getElementById('neighbourhood') as HTMLSelectElement;
const bounds:maplibregl.LngLatBoundsLike=[[77.30,12.65],[77.95,13.35]];
const started=performance.now();
const correlation_id=crypto.randomUUID();
function log(stage:string,cause:string){console.info(JSON.stringify({operation:'bengaluru_preview',stage,cause,correlation_id,elapsed_ms:Math.round(performance.now()-started)}));}
function failure(stage:string,cause:string){status.textContent='A map resource failed. Reload to retry.';console.warn(JSON.stringify({operation:'bengaluru_preview',stage,cause,correlation_id,elapsed_ms:Math.round(performance.now()-started)}));}
const response=await fetch('./style.json');
if(!response.ok){failure('style','unavailable');throw Error('Local map style unavailable');}
const style=await response.json() as maplibregl.StyleSpecification;
const tileOrigin=(document.querySelector('meta[name="tile-origin"]') as HTMLMetaElement).content;
const allowed=new Set([location.origin,tileOrigin]);
const padding={top:40,bottom:70,left:window.innerWidth>650?365:45,right:45};
const map=new lib.Map({container:'map',style,bounds,fitBoundsOptions:{padding},minZoom:8,maxZoom:20,
 maxBounds:[[77.20,12.55],[78.05,13.45]],
 transformRequest:url=>{const value=new URL(url,location.href);if(!allowed.has(value.origin))throw Error('Undeclared map origin');return {url:value.href,credentials:'same-origin'};}});
map.addControl(new lib.NavigationControl({visualizePitch:true}),'top-right');
map.addControl(new lib.ScaleControl({unit:'metric'}),'bottom-right');
map.addControl(new lib.FullscreenControl(),'top-right');
const fit=()=>map.fitBounds(bounds,{padding:{top:40,bottom:70,left:window.innerWidth>650?365:45,right:45},duration:700});
map.on('load',()=>{
 log('initial_render','loaded');
 map.addSource('coverage',{type:'geojson',data:{type:'Feature',properties:{},geometry:{type:'Polygon',coordinates:[[[77.30,12.65],[77.95,12.65],[77.95,13.35],[77.30,13.35],[77.30,12.65]]]}}});
 map.addLayer({id:'coverage-outline',type:'line',source:'coverage',paint:{'line-color':'#447566','line-width':1.5,'line-dasharray':[4,3]}});
});
document.getElementById('fit-city')!.addEventListener('click',fit);
document.getElementById('central')!.addEventListener('click',()=>map.flyTo({center:[77.5946,12.9716],zoom:14,duration:700}));
document.getElementById('reload')!.addEventListener('click',()=>location.reload());
document.getElementById('coordinates')!.addEventListener('submit',event=>{
 event.preventDefault();const lon=Number((document.getElementById('longitude') as HTMLInputElement).value),lat=Number((document.getElementById('latitude') as HTMLInputElement).value);
 if(lon<77.30||lon>77.95||lat<12.65||lat>13.35){status.textContent='Those coordinates are outside this Bengaluru preview.';return;}
 map.flyTo({center:[lon,lat],zoom:16.5,duration:700});
});
try{
 const response=await fetch('./places.json');if(!response.ok)throw Error('unavailable');
 const places=await response.json() as {name:string;lon:number;lat:number}[];
 for(const place of places){const option=document.createElement('option');option.textContent=place.name;option.value=JSON.stringify([place.lon,place.lat]);select.append(option);}
 select.addEventListener('change',()=>{if(select.value)map.flyTo({center:JSON.parse(select.value) as [number,number],zoom:14,duration:700});});
}catch{failure('places','unavailable');}
map.on('error',()=>failure('render','resource_unavailable'));
map.on('movestart',()=>{status.textContent='Loading map detail…';});
map.on('move',()=>{const c=map.getCenter();output.textContent=`${c.lng.toFixed(5)}, ${c.lat.toFixed(5)} · Zoom ${map.getZoom().toFixed(1)}`;});
map.on('idle',()=>{
 log('idle','observed');
 if(!map.isStyleLoaded()||!map.areTilesLoaded())return;
 const buildings=map.queryRenderedFeatures({layers:['buildings']}).length;
 const labels=map.queryRenderedFeatures({layers:['building-labels']}).length;
 status.textContent=map.getZoom()<13?'Map ready · Zoom in for buildings and local detail.':`Map ready · ${buildings} building footprints · ${labels} building labels`;
 const c=map.getCenter();output.textContent=`${c.lng.toFixed(5)}, ${c.lat.toFixed(5)} · Zoom ${map.getZoom().toFixed(1)}`;
});
map.on('click',event=>{
 const priority=['address-points','poi-labels','building-labels','buildings','address-areas','place-labels','roads','local-roads'];
 const features=map.queryRenderedFeatures(event.point,{layers:priority});
 // Select the actual clicked feature; do not borrow a named road or a site's
 // address for an unnamed building inside it.
 const feature=priority.map(id=>features.find(f=>f.layer.id===id)).find(Boolean);if(!feature)return;
 const props=feature.properties??{};
 const text=(key:string)=>typeof props[key]==='string'?props[key].trim():typeof props[key]==='number'?String(props[key]):'';
 const body=document.createElement('div');body.setAttribute('role','region');body.setAttribute('aria-label','Map feature details');
 const title=document.createElement('h2');title.textContent=text('name_en')||text('name')||text('addr:housename')||(feature.sourceLayer==='addresses'?'Address point or area':'Unnamed map feature');body.append(title);
 const description=document.createElement('p');description.textContent=text('class')||feature.sourceLayer||'OpenStreetMap feature';body.append(description);
 const heading=document.createElement('h3');heading.textContent='Address';body.append(heading);
 const labels:Record<string,string>={full:'Full address',housename:'Building name',housenumber:'House / building number',street:'Street',place:'Place',suburb:'Area / suburb',neighbourhood:'Neighbourhood',neighborhood:'Neighbourhood',locality:'Locality',hamlet:'Hamlet',village:'Village',town:'Town',city:'City',district:'District',subdistrict:'Subdistrict',state:'State',province:'Province',postcode:'PIN / postal code',country:'Country',unit:'Unit',floor:'Floor',level:'Level',door:'Door',block:'Block',wing:'Wing',flats:'Flats',flat:'Flat',building:'Building',landmark:'Landmark',quarter:'Quarter',street_1:'Additional street',city_1:'Additional city',parentstreet:'Parent street',plot:'Plot',number:'Number',survey_number:'Survey number',digiPin:'DIGIPIN'};
 const keys=Object.keys(props).filter(k=>k.startsWith('addr:')&&text(k));
 if(keys.length){
  const fields=document.createElement('dl');fields.className='address-fields';fields.setAttribute('aria-label','Address fields');
  for(const key of keys.sort((a,b)=>Object.keys(labels).indexOf(a.slice(5))-Object.keys(labels).indexOf(b.slice(5)))){
   const term=document.createElement('dt');term.textContent=labels[key.slice(5)]??key.slice(5);
   const value=document.createElement('dd');value.textContent=text(key);fields.append(term,value);
  }
  body.append(fields);
 }else{
  const missing=document.createElement('p');missing.className='address-note';missing.textContent='No address recorded for this feature.';body.append(missing);
 }
 const note=document.createElement('p');note.className='address-note';note.textContent='OpenStreetMap · source dated 18 October 2026. Only recorded fields are shown.';body.append(note);
 new lib.Popup({closeButton:true,maxWidth:'340px'}).setLngLat(event.lngLat).setDOMContent(body).addTo(map);
});
