import {resolve} from 'node:path';
import product from '../../apps/web/vite.config';
// The product's own build. Everything else the page asks for is answered by navigate/fixture.ts, so this needs no Docker and no Go.
// The development server cannot be used: it does not serve the map's worker file.
const port=Number(process.env.MAPS_NAVIGATE_PORT??8793);
export default {...product,root:resolve(import.meta.dirname,'../../apps/web'),
 define:{'import.meta.env.VITE_PUBLIC_MAP_RELEASE':JSON.stringify(`http://127.0.0.1:${port}/assets/${'a'.repeat(64)}/release.json`)},
 build:{...product.build,outDir:resolve(import.meta.dirname,'../../.tools/navigate-build'),emptyOutDir:true,reportCompressedSize:false},
 preview:{host:'127.0.0.1',port,strictPort:true}};
