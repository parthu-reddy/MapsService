import { defineConfig } from 'vite';
import {maplibreAssets} from '../../scripts/dev/maplibre-assets.mjs';
export default defineConfig({
 base:process.env.MAPS_PUBLIC_BASE||"/",
 plugins:[maplibreAssets()],
 server:{host:'127.0.0.1',port:8784,strictPort:true,proxy:{'/api/':{target:'http://127.0.0.1:8780',changeOrigin:false}}},
 build:{target:'es2022',sourcemap:false},
});
