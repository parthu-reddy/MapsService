import { defineConfig } from 'vite';
import {maplibreAssets,maplibrePreload} from '../../scripts/dev/maplibre-assets.mjs';
import {webCompression} from '../../scripts/dev/web-compression.mjs';
export default defineConfig({
 base:process.env.MAPS_PUBLIC_BASE||"/",
 plugins:[maplibreAssets(),maplibrePreload(),webCompression()],
 server:{host:'127.0.0.1',port:8784,strictPort:true,proxy:{'/api/':{target:'http://127.0.0.1:8780',changeOrigin:false}}},
 // The manifest names the entry chunk and its static imports, which the initial JavaScript budget adds up.
 // Files stay files: the page's security policy (deploy/Caddyfile.cloudflare) loads no font from inside a stylesheet.
 build:{target:'es2022',assetsInlineLimit:0,sourcemap:false,manifest:true,rolldownOptions:{
  // motion (inside @labouffe/ui) marks its modules "use client" for server-component bundlers. This is a client-only
  // bundle, so dropping the directive changes nothing; every other warning still prints.
  onwarn(warning,warn){if(warning.code==='MODULE_LEVEL_DIRECTIVE'&&warning.message.includes('"use client"'))return;warn(warning);},
 }},
});
