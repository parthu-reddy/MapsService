// MapLibre's ESM worker loads its shared module by a relative URL. Preserve both
// local files beside Vite's main module, including deployments under a base path.
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
export function maplibreAssets(){
  return {name:'maps-local-maplibre-worker',generateBundle(){
    for(const name of ['maplibre-gl-worker.mjs','maplibre-gl-shared.mjs'])this.emitFile({type:'asset',fileName:'assets/'+name,source:readFileSync(resolve(import.meta.dirname,'../../apps/web/node_modules/maplibre-gl/dist',name))});
  }};
}
