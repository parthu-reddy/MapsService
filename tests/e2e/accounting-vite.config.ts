import {resolve} from 'node:path';
import {maplibreAssets} from '../../scripts/dev/maplibre-assets.mjs';
export default {root:resolve(import.meta.dirname,'../../examples/tile-accounting'),resolve:{alias:{'maplibre-gl':resolve(import.meta.dirname,'../../apps/web/node_modules/maplibre-gl')}},plugins:[maplibreAssets()],build:{target:'es2022'}};
