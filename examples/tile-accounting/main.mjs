import {Map, addProtocol} from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
const config = await (await fetch('/config.json')).json();
let entries, dataOffset, map, reads = [], logical = [], cache = new globalThis.Map();
const status = document.querySelector('[role=status]');
async function range(start, length, signal) {
  const response = await fetch(config.archive, {headers:{Range:`bytes=${start}-${start+length-1}`}, credentials:'omit', signal});
  if(response.status !== 206 || response.headers.get('Content-Range') !== `bytes ${start}-${start+length-1}/${config.archive_bytes}`) throw Error('range_contract');
  const data = new Uint8Array(await response.arrayBuffer());
  if(data.byteLength !== length) throw Error('range_length');
  reads.push({start, length}); return data;
}
async function directory(signal) {
  if(entries) return;
  const header = await range(0,127,signal), view = new DataView(header.buffer);
  if(new TextDecoder().decode(header.slice(0,8)) !== 'PMTiles\u0003' || header[97] !== 1 || header[98] !== 2) throw Error('bounded_archive_contract');
  const integer = offset => {const value=Number(view.getBigUint64(offset,true));if(!Number.isSafeInteger(value))throw Error('archive_integer');return value;};
  const root = await range(integer(8),integer(16),signal);dataOffset=integer(56);
  let at=0;
  const next = () => {let value=0,scale=1;for(let i=0;i<8;i++){if(at>=root.length)throw Error('directory_end');const byte=root[at++];value+=(byte&127)*scale;if(!(byte&128))return value;scale*=128;}throw Error('directory_varint');};
  const count=next();if(count<1||count>256)throw Error('directory_budget');
  const result=[];let id=0;
  for(let i=0;i<count;i++){id+=next();result.push({id});}
  for(const entry of result){if(next()!==1)throw Error('only_bounded_single_tile_entries');}
  for(const entry of result)entry.length=next();
  for(let i=0;i<count;i++){const offset=next();result[i].offset=offset ? offset-1 : result[i-1].offset+result[i-1].length;}
  if(at!==root.length)throw Error('directory_trailing');entries=result;
}
function tileId(z,x,y) {
  let id=(4**z-1)/3;
  for(let scale=2**(z-1);scale>=1;scale/=2){const rx=Number(Boolean(x&scale)),ry=Number(Boolean(y&scale));id+=scale*scale*((3*rx)^ry);if(!ry){if(rx){x=scale-1-x;y=scale-1-y;}[x,y]=[y,x];}}
  return id;
}
addProtocol('accounting', async (params, controller) => {
  const [z,x,y]=params.url.slice('accounting://'.length).split('/').map(Number),key=`${z}/${x}/${y}`;
  const observation={key, cache_hit:cache.has(key)};logical.push(observation);
  if(cache.has(key))return {data:cache.get(key).slice().buffer};
  await directory(controller.signal);
  const entry=entries.find(entry=>entry.id===tileId(z,x,y));
  if(!entry){observation.empty=true;cache.set(key,new Uint8Array());return {data:new ArrayBuffer(0)};}
  // Deliberately bounded fragmented reader: one tile can require several HTTP ranges.
  const chunks=[];
  for(let offset=0;offset<entry.length;offset+=256)chunks.push(await range(dataOffset+entry.offset+offset,Math.min(256,entry.length-offset),controller.signal));
  const packed=new Uint8Array(entry.length);let offset=0;for(const chunk of chunks){packed.set(chunk,offset);offset+=chunk.length;}
  const decoded=new Uint8Array(await new Response(new Blob([packed]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
  const digest=[...new Uint8Array(await crypto.subtle.digest('SHA-256',decoded))].map(x=>x.toString(16).padStart(2,'0')).join('');
  if(digest !== config.expected[key])throw Error('independent_tile_digest');
  observation.decoded_sha256=digest;observation.decoded_bytes=decoded.byteLength;cache.set(key,decoded);
  return {data:decoded.slice().buffer};
});
// Header/root is loaded once before parallel renderer tile requests.
await directory(new AbortController().signal);
function render() {
  if(map){map.remove();reads=[];}logical=[];status.textContent='Loading';
  map=new Map({container:'map',center:[77.596,12.974],zoom:14,fadeDuration:0,renderWorldCopies:false,
    style:{version:8,sources:{fixture:{type:'vector',tiles:['accounting://{z}/{x}/{y}'],minzoom:0,maxzoom:14,bounds:[77.58,12.96,77.62,13],attribution:'Self-authored synthetic fixture'}},
      layers:[{id:'background',type:'background',paint:{'background-color':'#eef3e7'}},{id:'roads',type:'line',source:'fixture','source-layer':'roads',paint:{'line-color':'#123ad0','line-width':5}}]}});
  map.on('error',()=>status.textContent='Failed');
  map.on('idle',()=>{
    if(status.textContent==='Failed')return;
    const refs=[...new Set(map.queryRenderedFeatures().map(f=>f.properties.feature_ref))].sort();
    document.querySelector('#report').textContent=JSON.stringify({logical,reads,refs,cache_kind:'browser tile-reader memory; edge is a separate exact-range cache'});
    status.textContent='Ready';
  });
}
document.querySelector('#repeat').onclick=render;
render();
