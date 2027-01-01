import {createRequire,registerHooks} from 'node:module';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
/** Lets Node load the page's own components: the page's bundler compiles them, as it does for the build. */
export const web=new URL('../../apps/web/',import.meta.url),require=createRequire(new URL('package.json',web));
const {transformSync}=await import(createRequire(require.resolve('vite')).resolve('rolldown/utils'));
const ours=url=>url?.startsWith(new URL('src/',web).href);
const bundled=url=>ours(url)||url?.includes('/@labouffe/ui/dist/');
registerHooks({
 resolve(s,c,next){
  // A stylesheet says nothing here.
  if(s.endsWith('.css'))return {url:'data:text/javascript,',shortCircuit:true};
  // The shared components are published for a bundler too: their files are named without an ending.
  if(!bundled(c.parentURL)||!s.startsWith('.')||/\.[a-z]+$/.test(s))return next(s,c);
  for(const end of ['.ts','.tsx','.js','/index.js'])try{return next(s+end,c);}catch{/* not this one */}
  return next(s,c);
 },
 load(url,c,next){
  if(!ours(url)||!/\.tsx?$/.test(url))return next(url,c);
  const path=fileURLToPath(url),{code,errors}=transformSync(path,readFileSync(path,'utf8'),{jsx:{runtime:'automatic'}});
  if(errors.length)throw Error(errors[0].message);
  return {format:'module',shortCircuit:true,source:code.replaceAll('import.meta.env','({BASE_URL:"/"})')};
 }});
export const component=path=>import(new URL('src/'+path,web).href);
