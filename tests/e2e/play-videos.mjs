// Reads a JSON list of video paths on stdin; opens each from disk in Chromium, as index.html does, and moves to its end.
import {chromium} from '@playwright/test';
import {pathToFileURL} from 'node:url';
import path from 'node:path';
const folder=process.argv[2],chunks=[];for await(const c of process.stdin)chunks.push(c);
const files=JSON.parse(Buffer.concat(chunks).toString()),result={};
const browser=await chromium.launch({channel:'chromium'});
const work=[...files];
await Promise.all(Array.from({length:4},async()=>{
 const page=await browser.newPage();await page.goto(pathToFileURL(path.join(folder,'runs.json')).href);
 for(let file;(file=work.shift())!==undefined;)result[file]=await page.evaluate(async src=>{
  const v=document.createElement('video');v.muted=true;
  const on=name=>new Promise((ok,no)=>{v.addEventListener(name,ok,{once:true});v.addEventListener('error',()=>no(Error(v.error?.message||'media error')),{once:true});setTimeout(()=>no(Error('timeout')),20000);});
  try{
   const ready=on('loadeddata');v.src=src;await ready;
   const seconds=v.duration;if(!Number.isFinite(seconds)||seconds<=0)throw Error('no duration');
   const there=on('seeked');v.currentTime=seconds*.95;await there;
   if(!v.videoWidth||v.readyState<2)throw Error('no picture');
   return {seconds,width:v.videoWidth,height:v.videoHeight};
  }catch(e){return {error:String(e)};}finally{v.removeAttribute('src');v.load();}
 },pathToFileURL(path.join(folder,file)).href);
}));
await browser.close();process.stdout.write(JSON.stringify(result));
