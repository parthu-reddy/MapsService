// Caddy serves these copies as they are (file_server precompressed), so no request spends CPU compressing.
import {readdir,readFile,unlink,writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {promisify} from 'node:util';
import {brotliCompress,gzip,constants} from 'node:zlib';

const brotli=promisify(brotliCompress),gz=promisify(gzip);
const text=/\.(js|mjs|css|html|svg|json|txt)$/;
const copy=/\.(js|mjs|css|html|svg|json|txt)\.(br|gz)$/;

export async function precompress(directory){
  const files=(await readdir(directory,{recursive:true,withFileTypes:true})).filter(e=>e.isFile()).map(e=>join(e.parentPath,e.name));
  // An output directory outside the project is not emptied, so drop every older copy before writing this build's.
  await Promise.all(files.filter(f=>copy.test(f)).map(f=>unlink(f)));
  await Promise.all(files.filter(f=>text.test(f)).map(async file=>{
    const body=await readFile(file);
    if(body.length<=1024)return;
    const [br,zipped]=await Promise.all([
      brotli(body,{params:{[constants.BROTLI_PARAM_MODE]:constants.BROTLI_MODE_TEXT,[constants.BROTLI_PARAM_QUALITY]:11,[constants.BROTLI_PARAM_SIZE_HINT]:body.length}}),
      gz(body,{level:9})]);
    await Promise.all([['.br',br],['.gz',zipped]].filter(([,out])=>out.length<body.length).map(([suffix,out])=>writeFile(file+suffix,out)));
  }));
}
export function webCompression(){
  // After every plugin has written, including the MapLibre worker files; options.dir is the resolved build.outDir.
  return {name:'maps-web-compression',apply:'build',writeBundle:{order:'post',sequential:true,handler(options){return precompress(options.dir);}}};
}
