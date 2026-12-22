import {Map,NavigationControl,AttributionControl,addProtocol} from '../../../apps/web/node_modules/maplibre-gl';
import '../../../apps/web/node_modules/maplibre-gl/dist/maplibre-gl.css';
import {VerifiedAssets,loadVerified,readRelease} from '../../../apps/web/src/map-assets/load';
import './style.css';
addProtocol('verified',loadVerified);
document.querySelector('#app')!.innerHTML=`<header><span class="eyebrow">MAPSSERVICE · LOCAL ASSET REVIEW</span><h1>A map in your language.</h1><p>Tiny synthetic region · Hindi, Kannada and Latin fixtures</p><div class="controls"><button id="streets" aria-pressed="true">Streets</button><button id="dark" aria-pressed="false">Dark</button><button id="retry">Retry map resources</button><button id="north-south">North and south fixture view</button></div><p role="status">Checking local map resources…</p><p class="capabilities">Terrain and satellite unavailable — no admitted elevation or imagery data.</p></header><main><div id="map" aria-label="Synthetic regional map"></div></main><details><summary>Rendered evidence</summary><pre id="observed"></pre></details>`;
let map:Map|undefined, verified:VerifiedAssets|undefined, request:AbortController|undefined, generation=0;
const status=document.querySelector<HTMLElement>('[role=status]')!;
const index=new URL('./fixture.json',location.href);
let theme='streets';
async function render(){
  const current=++generation;request?.abort();request=new AbortController();map?.remove();map=undefined;verified?.close();
  status.textContent='Checking local map resources…';
  try{
    const config=await (await fetch(index,{signal:request.signal})).json();
    const release=await readRelease(config.release,request.signal);
    if(current!==generation)return;
    let failed=false;
    const refused=(error:Error)=>{if(current!==generation)return;failed=true;status.textContent='Map resource failed: '+error.message+'. Restore local resources and retry.';};
    const checked=verified=new VerifiedAssets(release,refused);
    map=new Map({container:'map',style:release.asset_url+'/styles/'+theme+'.json',center:[77.596,12.974],zoom:14,minZoom:12,maxZoom:17,attributionControl:false,localIdeographFontFamily:false,
      transformRequest:url=>{const resolved=new URL(url,location.href);if(![new URL(release.asset_url).origin,new URL(release.tilejson).origin].includes(resolved.origin))throw Error('Unapproved map asset origin');return {url:checked.owns(resolved.href)?checked.url(resolved.href):resolved.href,credentials:'omit'};}});
    map.addControl(new NavigationControl());map.addControl(new AttributionControl({compact:false}));
    map.on('error',e=>refused(e.error));
    map.on('idle',()=>{
      if(current!==generation||!map?.isStyleLoaded()||failed)return;
      const rows=Object.fromEntries(['land','water','buildings','roads','place-labels','pois'].map(id=>[id,map!.queryRenderedFeatures({layers:[id]}).map(f=>({id:f.id,properties:f.properties,sourceLayer:f.sourceLayer,geometry:f.geometry,screen:f.geometry.type==='Point'?map!.project(f.geometry.coordinates as [number,number]):null}))]));
      document.querySelector('#observed')!.textContent=JSON.stringify({theme,rows},null,2);
      if(rows.roads.length&&rows['place-labels'].some(f=>f.properties['name:hi']==='परीक्षण'&&f.properties['name:kn']==='ಪರೀಕ್ಷೆ'))status.textContent=theme==='dark'?'Dark map ready — local labels and icons loaded.':'Streets map ready — local labels and icons loaded.';
      else status.textContent='Map loaded; expected fixture labels are outside the view or hidden by collisions.';
    });
  }catch(e){if(current===generation)status.textContent=e instanceof Error?e.message:'Map resources failed. Retry.';}
}
for(const id of ['streets','dark'])document.getElementById(id)!.onclick=()=>{theme=id;for(const n of ['streets','dark'])document.getElementById(n)!.setAttribute('aria-pressed',String(id===n));document.documentElement.dataset.theme=id;void render();};
document.getElementById('retry')!.onclick=()=>void render();
document.getElementById('north-south')!.onclick=()=>map?.jumpTo({center:[77.6017,12.9786],zoom:14});
void render();
