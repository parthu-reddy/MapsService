import {test} from 'node:test';
import assert from 'node:assert/strict';
import {existsSync,mkdirSync,mkdtempSync,readFileSync,rmSync,writeFileSync} from 'node:fs';
import {randomBytes} from 'node:crypto';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {brotliDecompressSync,gunzipSync} from 'node:zlib';
import {precompress,webCompression} from '../../scripts/dev/web-compression.mjs';

const long=Buffer.from('compressible web text '.repeat(200));
const build=t=>{const dir=mkdtempSync(join(tmpdir(),'maps-web-'));t.after(()=>rmSync(dir,{recursive:true,force:true}));mkdirSync(join(dir,'assets'));return dir;};
const put=(dir,name,body)=>writeFileSync(join(dir,name),body);
const none=(dir,name)=>{for(const suffix of ['.br','.gz'])assert.equal(existsSync(join(dir,name+suffix)),false,name+suffix);};

test('every large text file gets brotli and gzip copies that decode to it',async t=>{
  const dir=build(t),names=['index.html',...['js','mjs','css','svg','json','txt'].map(e=>'assets/app.'+e)];
  for(const name of names)put(dir,name,long);
  await webCompression().writeBundle.handler({dir});
  for(const name of names){
    for(const [suffix,decode] of [['.br',brotliDecompressSync],['.gz',gunzipSync]]){
      const out=readFileSync(join(dir,name+suffix));
      assert.ok(out.length<long.length,name+suffix);assert.deepEqual(decode(out),long,name+suffix);
    }
    assert.deepEqual(readFileSync(join(dir,name)),long);
  }
});

test('small, incompressible and already compressed files get no copy',async t=>{
  const dir=build(t),files={'assets/small.js':long.subarray(0,1024),'assets/random.js':randomBytes(4096),
    'assets/sprite.png':long,'assets/font.woff2':long,'assets/range.pbf':long};
  for(const [name,body] of Object.entries(files))put(dir,name,body);
  await precompress(dir);
  for(const name of Object.keys(files))none(dir,name);
});

test('copies from an older build do not outlive a changed or removed original',async t=>{
  const dir=build(t);
  put(dir,'assets/app.js',long);put(dir,'assets/old.js',long);put(dir,'assets/shrunk.js',long);
  put(dir,'assets/data.pbf.gz','not a copy of ours');
  await precompress(dir);
  const changed=Buffer.from('a different build '.repeat(200));
  put(dir,'assets/app.js',changed);put(dir,'assets/shrunk.js','tiny');rmSync(join(dir,'assets/old.js'));
  await precompress(dir);
  assert.deepEqual(brotliDecompressSync(readFileSync(join(dir,'assets/app.js.br'))),changed);
  assert.deepEqual(gunzipSync(readFileSync(join(dir,'assets/app.js.gz'))),changed);
  none(dir,'assets/old.js');none(dir,'assets/shrunk.js');
  assert.ok(existsSync(join(dir,'assets/data.pbf.gz')));
});
