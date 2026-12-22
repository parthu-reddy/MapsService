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
export function repairContextCleanup(code,version){
  if(version!=='6.15.0'||createHash('sha256').update(code).digest('hex')!==pinnedHash||code.split(destroyStart).length!==2)throw Error('MAPLIBRE_CONTEXT_CLEANUP_PIN_MISMATCH');
  return code.replace(destroyStart,'destroy(){TE().off(SE,this._rtlPluginLoaded);this._frameRequest&&=(this._frameRequest.abort(),null),this._loadStyleRequest');
}
// The page asks for the two things the map would otherwise wait for: the workspace chunk (MapLibre with it) and the
// MapLibre worker, which is only requested once a map exists. MapLibre 6.15 names its worker beside its own module,
// with its version as the query, and starts it as a module worker; the preload must use that exact URL.
export function maplibrePreload(){
  let base='/';
  return {name:'maps-startup-preload',apply:'build',configResolved(config){base=config.base;},
    transformIndexHtml:{order:'post',handler(_html,{bundle}){
      const chunks=Object.values(bundle).filter(file=>file.type==='chunk');
      const closure=(start,seen=new Set())=>{
        if(start&&!seen.has(start.fileName)){seen.add(start.fileName);for(const name of start.imports)closure(bundle[name],seen);}
        return seen;
      };
      const entry=chunks.find(chunk=>chunk.isEntry),workspace=chunks.find(chunk=>chunk.facadeModuleId?.replaceAll('\\','/').endsWith('/src/map/Workspace.tsx'));
      if(!entry||!workspace)throw Error('MAPS_STARTUP_PRELOAD_CHUNK_MISSING');
      // Vite already preloads what the entry imports; only the rest of the workspace is added.
      const already=closure(entry);
      const files=[...closure(workspace)].filter(name=>!already.has(name));
      const {version}=JSON.parse(readFileSync(resolve(import.meta.dirname,'../../apps/web/node_modules/maplibre-gl/package.json'),'utf8'));
      files.push('assets/maplibre-gl-worker.mjs?v='+version);
      return files.map(file=>({tag:'link',attrs:{rel:'modulepreload',crossorigin:true,href:base+file},injectTo:'head'}));
    }}};
}
export function maplibreAssets(){
  return {name:'maps-local-maplibre-worker',enforce:'pre',transform(code,id){
    if(!id.replaceAll('\\','/').endsWith('/maplibre-gl/dist/maplibre-gl.mjs'))return null;
    const {version}=JSON.parse(readFileSync(resolve(import.meta.dirname,'../../apps/web/node_modules/maplibre-gl/package.json'),'utf8'));
    return {code:repairContextCleanup(code,version),map:null};
  },generateBundle(){
    for(const name of ['maplibre-gl-worker.mjs','maplibre-gl-shared.mjs'])this.emitFile({type:'asset',fileName:'assets/'+name,source:readFileSync(resolve(import.meta.dirname,'../../apps/web/node_modules/maplibre-gl/dist',name))});
  }};
}
