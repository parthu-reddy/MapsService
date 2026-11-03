import shared from './session-vite.config';
import {resolve} from 'node:path';
import {maplibreAssets} from '../../scripts/dev/maplibre-assets.mjs';
export default {...shared,resolve:{alias:[...shared.resolve.alias,{find:'maplibre-gl',replacement:resolve(import.meta.dirname,'../../apps/web/node_modules/maplibre-gl')}]},plugins:[maplibreAssets()],root:resolve(import.meta.dirname,'private-projections-app')};
