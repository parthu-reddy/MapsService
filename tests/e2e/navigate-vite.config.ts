import {resolve} from 'node:path';
import product from '../../apps/web/vite.config';
// The product's own page from its sources. Everything else it asks for is answered by navigate/fixture.ts, so this needs no Docker, no Go and no build.
const port=Number(process.env.MAPS_NAVIGATE_PORT??8793);
export default {...product,root:resolve(import.meta.dirname,'../../apps/web'),cacheDir:process.env.MAPS_NAVIGATE_CACHE??resolve(import.meta.dirname,'../../.tools/navigate-vite'),
 define:{'import.meta.env.VITE_PUBLIC_MAP_RELEASE':JSON.stringify(`http://127.0.0.1:${port}/assets/${'a'.repeat(64)}/release.json`)},
 server:{host:'127.0.0.1',port,strictPort:true,fs:{strict:false}}};
