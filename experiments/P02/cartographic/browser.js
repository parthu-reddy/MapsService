import {Map,NavigationControl} from './vendor/maplibre-gl.mjs';
const status=document.getElementById('status'),observed=document.getElementById('observed');
const allowed=new Set([location.origin,'http://127.0.0.1:8786']);
const map=new Map({container:'map',style:'style.json',center:[77.6005,12.974],zoom:14,minZoom:14,maxZoom:16,
  transformRequest:(url)=>{
    const resolved=new URL(url,location.href);if(!allowed.has(resolved.origin))throw new Error('Unexpected external asset origin: '+resolved.origin);
    return {url:resolved.href};
  }});
map.addControl(new NavigationControl());
map.on('error',event=>{status.textContent='Map error: '+event.error.message;});
map.on('load',()=>{status.textContent='Local map loaded; checking visible cartographic layers…';});
map.on('idle',()=>{
  if(!map.isStyleLoaded())return;
  const rows=Object.fromEntries(['roads','water','buildings','place-labels','road-labels'].map(layer=>[layer,map.queryRenderedFeatures({layers:[layer]}).map(f=>({id:f.id,sourceLayer:f.sourceLayer,properties:f.properties}))]));
  observed.textContent=JSON.stringify(rows,null,2);
  status.textContent=Object.values(rows).every(features=>features.length)?'Roads, water, buildings and labels are visible. Inspect label shaping and zoom/pan behaviour.':'Map loaded; some expected layers have no visible features at this view.';
});
