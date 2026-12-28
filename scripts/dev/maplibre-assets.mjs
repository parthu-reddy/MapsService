// MapLibre's ESM worker loads its shared module by a relative URL. Preserve both
// local files beside Vite's main module, including deployments under a base path.
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {createHash} from 'node:crypto';
// MapLibre 6.15.0 Style.destroy (native context loss) omits the RTL singleton
// unsubscribe owned by Style._remove. Do only that missing cleanup, once, before
// the existing destroy flow. Never edit installed package bytes or run _remove
// as well: it would duplicate source/dispatcher/GPU destruction.
const pinnedHash='41198b23679a7d8892183408bbef2eabdc74745beb90261f6be0f660b7aeb2fd';
const destroyStart='destroy(){this._frameRequest&&=(this._frameRequest.abort(),null),this._loadStyleRequest';
// The same release leaves tile expiry timers behind when a map is removed: one for a tile that left the view while it
// loaded, and one that a late tile sets afterwards. Each keeps the whole old map in memory until it runs out, up to 24 days
// for a tile that never changes. So a removed source ends its timers and sets no more; MapLibre never adds one back.
const timerRepairs=[
  ['onRemove(e){for(let e of this._inViewTiles.getAllTiles())','onRemove(e){this._removed=!0;for(let e in this._timers)clearTimeout(this._timers[e]);this._timers={};for(let e of this._inViewTiles.getAllTiles())'],
  ['let n=t.getExpiryTimeout();if(n){','let n=t.getExpiryTimeout();if(n&&!this._removed){'],
];
export function repairContextCleanup(code,version){
  if(version!=='6.15.0'||createHash('sha256').update(code).digest('hex')!==pinnedHash||[destroyStart,...timerRepairs.map(([from])=>from)].some(from=>code.split(from).length!==2))throw Error('MAPLIBRE_CONTEXT_CLEANUP_PIN_MISMATCH');
  return timerRepairs.reduce((out,[from,to])=>out.replace(from,to),code).replace(destroyStart,'destroy(){TE().off(SE,this._rtlPluginLoaded);this._frameRequest&&=(this._frameRequest.abort(),null),this._loadStyleRequest');
}
// Browsers end a Kannada, Gurmukhi or Tamil cluster at the mark that joins two letters, and MapLibre 6.15.0 draws each
// cluster alone, so ರಸ್ತೆ (road) came out in pieces with the mark showing. The worker, which lays text out, keeps such a pair
// together. Tamil joins only two pairs, as in ஸ்ரீ and க்ஷ; everywhere else its mark is meant to show.
const pinnedWorkerHash='1c69066368331aae63967ed24a9affcf962cf55fcc6d8f532a8b040f736dbcfa';
const clusterRule='/^\\p{gc=Mc}/u.test(t)}';
export function joinConjuncts(code,version){
  if(version!=='6.15.0'||createHash('sha256').update(code).digest('hex')!==pinnedWorkerHash||code.split(clusterRule).length!==2)throw Error('MAPLIBRE_CONJUNCT_PIN_MISMATCH');
  return code.replace(clusterRule,()=>clusterRule.slice(0,-1)+String.raw`||/[\u0C95-\u0CB9\u0CDE]\u0CBC?\u0CCD$/.test(e)&&/^[\u0C95-\u0CB9\u0CDE]/.test(t)||/[\u0A15-\u0A39\u0A59-\u0A5E]\u0A3C?\u0A4D$/.test(e)&&/^[\u0A15-\u0A39]/.test(t)||/[\u0BB6\u0BB8]\u0BCD$/.test(e)&&/^\u0BB0\u0BC0/.test(t)||/\u0B95\u0BCD$/.test(e)&&/^\u0BB7/.test(t)}`);
}
// The worker is cached for good under its address, so the repaired one needs an address of its own.
export const workerQuery=version=>version+'-joined';
const workerAddress='return n.searchParams.set(`v`,l),n.href';
function addressWorker(code){
  if(code.split(workerAddress).length!==2)throw Error('MAPLIBRE_WORKER_ADDRESS_MISMATCH');
  return code.replace(workerAddress,()=>'return n.searchParams.set(`v`,l+`'+workerQuery('')+'`),n.href');
}
// The page asks for the two things the map would otherwise wait for: the workspace chunk (MapLibre with it) and the
// MapLibre worker, which is only requested once a map exists. MapLibre 6.15 names its worker beside its own module,
// with a query (workerQuery), and starts it as a module worker; the preload must use that exact URL.
export function maplibrePreload(){
  let base='/';
  return {name:'maps-startup-preload',apply:'build',configResolved(config){base=config.base;},
    transformIndexHtml:{order:'post',handler(_html,{bundle}){
      const chunks=Object.values(bundle).filter(file=>file.type==='chunk');
      const closure=(start,seen=new Set())=>{
        if(start&&!seen.has(start.fileName)){seen.add(start.fileName);for(const name of start.imports)closure(bundle[name],seen);}
        return seen;
      };
      const entry=chunks.find(chunk=>chunk.isEntry),workspace=chunks.find(chunk=>chunk.facadeModuleId?.replaceAll('\\','/').endsWith('/src/shell/Shell.tsx'));
      if(!entry||!workspace)throw Error('MAPS_STARTUP_PRELOAD_CHUNK_MISSING');
      // Vite already preloads what the entry imports; only the rest of the workspace is added.
      const already=closure(entry);
      const files=[...closure(workspace)].filter(name=>!already.has(name));
      const {version}=JSON.parse(readFileSync(resolve(import.meta.dirname,'../../apps/web/node_modules/maplibre-gl/package.json'),'utf8'));
      files.push('assets/maplibre-gl-worker.mjs?v='+workerQuery(version));
      return files.map(file=>({tag:'link',attrs:{rel:'modulepreload',crossorigin:true,href:base+file},injectTo:'head'}));
    }}};
}
export function maplibreAssets(){
  return {name:'maps-local-maplibre-worker',enforce:'pre',transform(code,id){
    if(!id.replaceAll('\\','/').endsWith('/maplibre-gl/dist/maplibre-gl.mjs'))return null;
    const {version}=JSON.parse(readFileSync(resolve(import.meta.dirname,'../../apps/web/node_modules/maplibre-gl/package.json'),'utf8'));
    return {code:addressWorker(repairContextCleanup(code,version)),map:null};
  },generateBundle(){
    const installed=name=>readFileSync(resolve(import.meta.dirname,'../../apps/web/node_modules/maplibre-gl',name),'utf8');
    this.emitFile({type:'asset',fileName:'assets/maplibre-gl-worker.mjs',source:joinConjuncts(installed('dist/maplibre-gl-worker.mjs'),JSON.parse(installed('package.json')).version)});
    this.emitFile({type:'asset',fileName:'assets/maplibre-gl-shared.mjs',source:installed('dist/maplibre-gl-shared.mjs')});
  }};
}
