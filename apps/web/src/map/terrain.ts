import type {RasterDEMSourceSpecification} from 'maplibre-gl';
import {publicJSON} from './release';
import {anySignal} from '../signals';

export type TerrainMetadata={dem_release:string;source:string;source_date:string;vertical_datum:string;attribution:string;height_model:'surface'|'bare_earth'|'synthetic';resolution_m:number;native_maxzoom:number;synthetic:boolean};
export type TerrainCapabilities={version:1;release:string;bounds:[number,number,number,number];minzoom:number;maxzoom:number;tile_size:256;encoding:'mapbox';encoding_step_m:0.1;source_accuracy:'unverified';dem:string;hillshade:string;metadata:TerrainMetadata};
const keys=(value:Record<string,unknown>,expected:string[])=>Object.keys(value).sort().join(',')===[...expected].sort().join(',');
const object=(v:unknown):v is Record<string,unknown>=>typeof v==='object'&&v!==null&&!Array.isArray(v);
const text=(v:unknown,limit:number):v is string=>typeof v==='string'&&v.length>0&&new TextEncoder().encode(v).length<=limit&&!/[\u0000-\u001f\u007f]/.test(v);
const integer=(v:unknown):v is number=>typeof v==='number'&&Number.isInteger(v)&&v>=0&&v<=14;

// A configured same-origin resource is the only terrain authority. No source,
// URL, admission state or precision is taken from a view link or browser store.
export function terrainPrefix(raw:string,origin:string):string {
 const u=new URL(raw,origin);
 if(u.origin!==new URL(origin).origin||u.username||u.password||u.search||u.hash||!(u.protocol==='https:'||u.protocol==='http:'&&['127.0.0.1','localhost','[::1]'].includes(u.hostname))||!/^\/(?:[A-Za-z0-9_-]+\/)+capabilities\.json$/.test(u.pathname))throw Error('Invalid elevation configuration.');
 return u.href.slice(0,-'capabilities.json'.length);
}

export function parseTerrain(value:unknown,rawURL:string,origin:string):TerrainCapabilities {
 const prefix=terrainPrefix(rawURL,origin);
 if(!object(value)||!keys(value,['version','release','bounds','minzoom','maxzoom','tile_size','encoding','encoding_step_m','source_accuracy','dem','hillshade','metadata'])||value.version!==1||typeof value.release!=='string'||!/^sha256:[a-f0-9]{64}$/.test(value.release)||value.tile_size!==256||value.encoding!=='mapbox'||value.encoding_step_m!==.1||value.source_accuracy!=='unverified'||!integer(value.minzoom)||!integer(value.maxzoom)||value.minzoom>value.maxzoom)throw Error('Invalid elevation capabilities.');
 const b=value.bounds;
 if(!Array.isArray(b)||b.length!==4||!b.every(n=>typeof n==='number'&&Number.isFinite(n))||b[0]<-180||b[2]>180||b[1]<-85.051129||b[3]>85.051129||b[0]>=b[2]||b[1]>=b[3])throw Error('Invalid elevation coverage.');
 const m=value.metadata;
 if(!object(m)||!keys(m,['dem_release','source','source_date','vertical_datum','attribution','height_model','resolution_m','native_maxzoom','synthetic'])||m.dem_release!==value.release||m.native_maxzoom!==value.maxzoom||!text(m.source,200)||!text(m.source_date,40)||!text(m.vertical_datum,120)||!text(m.attribution,2048)||!['surface','bare_earth','synthetic'].includes(String(m.height_model))||typeof m.synthetic!=='boolean'||m.height_model==='synthetic'&&!m.synthetic||typeof m.resolution_m!=='number'||!Number.isFinite(m.resolution_m)||m.resolution_m<1)throw Error('Invalid elevation provenance.');
 const root=prefix+value.release.slice(7)+'/';
 if(value.dem!==root+'dem/{z}/{x}/{y}.png'||value.hillshade!==root+'hillshade/{z}/{x}/{y}.png')throw Error('Elevation resource identity changed.');
 return value as TerrainCapabilities;
}

export async function loadTerrain(rawURL:string,origin:string,signal:AbortSignal):Promise<TerrainCapabilities>{
 const started=performance.now();let stage='configuration',requestID:string|null=null;
 try{
  terrainPrefix(rawURL,origin);
  const deadline=anySignal([signal,AbortSignal.timeout(3000)]);
  stage='capability_transport';
  const response=await fetch(new URL(rawURL,origin),{credentials:'omit',cache:'no-store',redirect:'error',signal:deadline});
  requestID=response.headers.get('X-Request-ID')?.match(/^[a-zA-Z0-9-]{1,80}$/)?.[0]??null;
  if(!response.ok||response.headers.get('cache-control')!=='no-store'||!response.headers.get('content-type')?.startsWith('application/json'))throw Error('unavailable');
  stage='capability_decode';
  return parseTerrain(await publicJSON(response,16384),rawURL,origin);
 }catch{
  if(!signal.aborted)console.info(JSON.stringify({operation:'terrain',stage,request_id:requestID,elapsed_ms:Math.max(0,Math.round(performance.now()-started)),error_kind:stage==='configuration'?'invalid_configuration':stage==='capability_transport'?'capability_unavailable':'invalid_capabilities'}));
  throw Error('Elevation is unavailable.');
 }
}

export function terrainSource(c:TerrainCapabilities):RasterDEMSourceSpecification {
 // MapLibre attribution accepts HTML. Escape the source notice as literal text.
 const attribution=c.metadata.attribution.replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]!));
 return {type:'raster-dem',tiles:[c.dem],tileSize:256,minzoom:c.minzoom,maxzoom:c.maxzoom,bounds:c.bounds,encoding:'mapbox',attribution};
}

// Freeze the full display contract, including footprint/provenance, rather
// than treating an unchanged release label as proof that its content is stable.
export function terrainIdentity(c:TerrainCapabilities):string {
 const m=c.metadata;
 return JSON.stringify([c.version,c.release,c.bounds,c.minzoom,c.maxzoom,c.tile_size,c.encoding,c.encoding_step_m,c.source_accuracy,c.dem,c.hillshade,m.dem_release,m.source,m.source_date,m.vertical_datum,m.attribution,m.height_model,m.resolution_m,m.native_maxzoom,m.synthetic]);
}
