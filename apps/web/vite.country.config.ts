import {defineConfig} from 'vite';
import {maplibreAssets} from '../../scripts/dev/maplibre-assets.mjs';
export default defineConfig({base:'/',plugins:[maplibreAssets()],build:{target:'es2022',sourcemap:false,rollupOptions:{input:'country.html'}}});
