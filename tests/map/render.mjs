import {readFile} from 'node:fs/promises';
import {createRequire,registerHooks} from 'node:module';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
/** Draws one of the page's own components on the server, as it is before any effect has run: no browser, no build. */
const web=new URL('../../apps/web/',import.meta.url),require=createRequire(new URL('package.json',web));
// The page's own bundler compiles the components, as it does for the build.
const {transformSync}=await import(createRequire(require.resolve('vite')).resolve('rolldown/utils'));
const ours=url=>url?.startsWith(new URL('src/',web).href);
const bundled=url=>ours(url)||url?.includes('/@labouffe/ui/dist/');
registerHooks({
 resolve(s,c,next){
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
const React=require('react');
// The server draws once, so a store is read once; React asks for a second reader that the page never needs.
React.useSyncExternalStore=(_,read)=>read();
export const {createElement}=React;
const {renderToStaticMarkup}=require('react-dom/server');
export const component=path=>import(new URL('src/'+path,web).href);
export const draw=(Component,props)=>renderToStaticMarkup(createElement(Component,props));
export const source=path=>readFile(new URL('src/'+path,web),'utf8');
