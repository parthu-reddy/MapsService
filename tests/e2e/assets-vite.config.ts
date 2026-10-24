import {resolve} from 'node:path';
import {maplibreAssets} from '../../scripts/dev/maplibre-assets.mjs';
export default {root:resolve(import.meta.dirname,'assets-app'),base:process.env.MAPS_PUBLIC_BASE||'/',plugins:[maplibreAssets()],build:{target:'es2022',sourcemap:false}};
