import { defineConfig } from 'vite';
import {maplibreAssets} from '../../scripts/dev/maplibre-assets.mjs';
export default defineConfig({
 base:process.env.MAPS_PUBLIC_BASE||"/",
 plugins:[maplibreAssets()],
 server:{host:'127.0.0.1',port:8784,strictPort:true,proxy:{'/api/':{target:'http://127.0.0.1:8780',changeOrigin:false}}},
 build:{target:'es2022',sourcemap:false,rolldownOptions:{
  // motion (inside @labouffe/ui) marks its modules "use client" for server-component bundlers. This is a client-only
  // bundle, so dropping the directive changes nothing; every other warning still prints.
  onwarn(warning,warn){if(warning.code==='MODULE_LEVEL_DIRECTIVE'&&warning.message.includes('"use client"'))return;warn(warning);},
 }},
});
