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
export function maplibreAssets(){
  return {name:'maps-local-maplibre-worker',enforce:'pre',transform(code,id){
    if(!id.replaceAll('\\','/').endsWith('/maplibre-gl/dist/maplibre-gl.mjs'))return null;
    const {version}=JSON.parse(readFileSync(resolve(import.meta.dirname,'../../apps/web/node_modules/maplibre-gl/package.json'),'utf8'));
    return {code:repairContextCleanup(code,version),map:null};
  },generateBundle(){
    for(const name of ['maplibre-gl-worker.mjs','maplibre-gl-shared.mjs'])this.emitFile({type:'asset',fileName:'assets/'+name,source:readFileSync(resolve(import.meta.dirname,'../../apps/web/node_modules/maplibre-gl/dist',name))});
  }};
}
