import {Map as MapGL,NavigationControl,ScaleControl,AttributionControl} from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import '@labouffe/ui/labouffe-ui.css';
import './country.css';
import {countryStyle} from './countryStyle';
const status=document.querySelector<HTMLElement>('#status')!,quality=document.querySelector<HTMLElement>('#quality')!,selection=document.querySelector<HTMLElement>('#selection')!;
let map:MapGL|undefined,assetPrefix='',tilePrefix='',failed=false,themeGeneration=0;
async function json(path:string){const response=await fetch(path,{credentials:'omit',redirect:'error',signal:AbortSignal.timeout(10000),cache:'no-store'});if(!response.ok)throw Error('Map resources are unavailable. Reload to retry.');return response.json();}
function showIndia(){if(map){if(!failed)status.textContent='Updating map view…';map.fitBounds([[67,5],[99,38]],{padding:30,duration:0});}}
void(async()=>{try{
 const info=await json('/preview.json');if(info.scope!=='local_country_basemap_preview'||info.production_ready!==false||!Number.isInteger(info.rejected_display_geometries)||info.rejected_display_geometries<0)throw Error('Invalid local map release.');
 quality.textContent=`Development preview · ${info.rejected_display_geometries.toLocaleString('en-IN')} polygon shapes omitted and recorded`;
 const release=await json(info.asset_release),base=new URL(release.asset_url),tiles=new URL(release.tilejson);
 if(base.origin!==location.origin||tiles.origin!==location.origin||!/^\/assets\/[a-f0-9]{64}$/.test(base.pathname)||!/^\/public\/[a-f0-9]{64}\/basemap.json$/.test(tiles.pathname))throw Error('Invalid local map resources.');
 assetPrefix=base.href+'/';tilePrefix=tiles.href.slice(0,tiles.href.lastIndexOf('/')+1);
 const initialStyle=countryStyle(await json(assetPrefix+'styles/streets.json'));
 map=new MapGL({container:'map',style:initialStyle,center:[80,23],zoom:4,minZoom:0,maxZoom:22,attributionControl:false,localIdeographFontFamily:false,transformRequest:raw=>{
  const url=new URL(raw,location.href);if(url.username||url.password||url.search||url.hash||![assetPrefix,tilePrefix].some(p=>url.href.startsWith(p)))throw Error('Unapproved map resource.');return {url:url.href,credentials:'omit'} as unknown as import('maplibre-gl').RequestParameters;
 }});
 map.addControl(new NavigationControl());map.addControl(new ScaleControl({unit:'metric'}));map.addControl(new AttributionControl({compact:false}));
 map.getCanvas().setAttribute('aria-label','Interactive India basemap');
 map.once('load',showIndia);map.on('idle',()=>{if(!failed)status.textContent='India basemap ready. Pan, zoom or choose coordinates.';});
 map.on('error',()=>{failed=true;status.textContent='A map resource failed. Reload to retry; the source archive stays intact.';});
 map.on('click',event=>{const hit=map!.queryRenderedFeatures(event.point).find(f=>typeof f.properties.feature_ref==='string');selection.textContent=hit?JSON.stringify({layer:hit.sourceLayer,...hit.properties},null,2):'No display feature at this point.';});
}catch(error){status.textContent=error instanceof Error?error.message:'Map unavailable. Reload to retry.';}})();
document.querySelector('#india')!.addEventListener('click',showIndia);
document.querySelector<HTMLSelectElement>('#theme')!.addEventListener('change',event=>{const theme=(event.target as HTMLSelectElement).value;if(map&&['streets','dark'].includes(theme)){const generation=++themeGeneration;status.textContent='Loading local map resources…';void json(assetPrefix+'styles/'+theme+'.json').then(raw=>{if(generation===themeGeneration){failed=false;map!.setStyle(countryStyle(raw));}}).catch(()=>{if(generation===themeGeneration){failed=true;status.textContent='A map resource failed. Reload to retry; the source archive stays intact.';}});}});
document.querySelector<HTMLFormElement>('#coordinate')!.addEventListener('submit',event=>{event.preventDefault();const lon=Number(document.querySelector<HTMLInputElement>('#lon')!.value),lat=Number(document.querySelector<HTMLInputElement>('#lat')!.value);if(map&&Number.isFinite(lon)&&Number.isFinite(lat)&&lon>=67&&lon<=99&&lat>=5&&lat<=38){if(!failed)status.textContent='Updating map view…';map.jumpTo({center:[lon,lat],zoom:14});selection.textContent=`Longitude ${lon}, latitude ${lat}`;}});
