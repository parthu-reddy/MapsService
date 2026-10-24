// @ts-ignore Served pinned local ESM vendor; package declarations supply types below.
import * as runtime from './vendor/maplibre-gl.mjs';
import type * as maplibregl from 'maplibre-gl';
import type {} from 'geojson';
const status=document.getElementById('status')!,observed=document.getElementById('observed')!;
const response=await fetch('./style.json');if(!response.ok)throw Error('Local style unavailable');
const style=await response.json() as maplibregl.StyleSpecification;
const source=style.sources.fixture as maplibregl.VectorSourceSpecification;
const allowed=new Set([location.origin,new URL(source.tiles![0]).origin]);
const map=new (runtime as typeof maplibregl).Map({container:'map',style,center:[77.5925,12.9725],zoom:16.5,minZoom:14,maxZoom:20,
  maxBounds:[[77.585,12.965],[77.600,12.980]],
  transformRequest:(url)=>{const u=new URL(url,location.href);if(!allowed.has(u.origin))throw Error('Undeclared asset origin');return {url:u.href};}});
map.addControl(new (runtime as typeof maplibregl).NavigationControl());
map.on('error',e=>{status.textContent='Map error: '+e.error.message;});
map.on('idle',()=>{
  if(!map.isStyleLoaded())return;
  const rows=Object.fromEntries(['roads','buildings','water','road-labels'].map(layer=>[layer,map.queryRenderedFeatures({layers:[layer]}).map(f=>({id:f.id,properties:f.properties}))]));
  observed.textContent=JSON.stringify(rows,null,2);
  status.textContent=rows.roads.length && rows.buildings.length && rows['road-labels'].length?'Actual Bengaluru streets, buildings and road labels are visible.':'Local sample loaded; zoom or pan within the available area.';
});
