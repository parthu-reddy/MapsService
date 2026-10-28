import {ReleaseClient} from './client.js';
import * as maplibregl from 'maplibre-gl';
const base = new URL('./', location.href).href;
const client = new ReleaseClient(base);
let map: maplibregl.Map;
let area = 1;
const status = document.querySelector<HTMLElement>('#status')!;
const output = document.querySelector<HTMLElement>('#output')!;
const reload = document.querySelector<HTMLButtonElement>('#reload')!;
function failed(error: unknown) {
  status.textContent = error instanceof Error ? error.message : 'RELEASE_UNAVAILABLE';
  reload.hidden = false;
}
async function start() {
  const pin = await client.connect();
  const style = await (await client.request('tiles', 'style.json')).json();
  map = new maplibregl.Map({container: 'map', style, center: [77.6, 12.97], zoom: 12,
    attributionControl: false, transformRequest: (url: string) => {
      const target = new URL(url,location.href).href;
      const allowed = new URL(pin.services.tiles,location.href).href;
      if (!target.startsWith(allowed)) throw new Error('RELEASE_CONTEXT_MISMATCH');
      // The pinned runtime forwards Fetch's omit value; its declaration only
      // lists include/same-origin. Match the existing public-client adapter and
      // verify actual ingress credentials in the owned browser fixture.
      return {url:target, credentials: 'omit'} as unknown as maplibregl.RequestParameters;
    }});
  map.on('error', (event) => failed(event.error));
  map.once('idle', () => {status.textContent = `Map ready: ${style.name}`;});
  document.querySelector<HTMLButtonElement>('#next')!.onclick = async () => {
    try {
      const source = await (await client.request('tiles', `area${++area}`)).json();
      (map.getSource('owned') as maplibregl.GeoJSONSource).setData(source);
      map.panBy([60,0],{duration:0});
      output.textContent = `Area ${area}: ${source.features[0].properties.release}`;
    } catch (error) {failed(error);}
  };
  document.querySelector<HTMLButtonElement>('#style')!.onclick=async()=>{
    try{const next=await(await client.request('tiles','dark.json')).json();map.setStyle(next);map.once('idle',()=>{status.textContent=`Map ready: ${next.name}`;});}catch(error){failed(error);}
  };
  for (const service of ['graph', 'search'] as const) {
    document.querySelector<HTMLButtonElement>(`#${service}`)!.onclick = async () => {
      try { const result = await (await client.request(service, 'query')).json();output.textContent = `${service}: ${result.release}`; }
      catch (error) {failed(error);}
    };
  }
}
reload.onclick = () => location.reload();
start().catch(failed);
