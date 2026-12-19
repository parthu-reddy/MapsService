import {expect,type BrowserContext,type Page} from '@playwright/test';
import {execFile,spawn} from 'node:child_process';
import {promisify} from 'node:util';
import {readFile,writeFile} from 'node:fs/promises';
import path from 'node:path';
const runFile=promisify(execFile);
export const root=path.resolve(import.meta.dirname,'../../..');
export const origin=process.env.MAPS_SESSION_ORIGIN!;
const project=process.env.MAPS_LIVE_COMPOSE_PROJECT??'maps-local-identity';
if(!/^maps-(?:local-identity|review-[a-z0-9]+)$/.test(project))throw Error('Use an owned Maps Compose project');
const container=(service:string)=>project+'-'+service+'-1';
// An owned review stack on this machine serves a throwaway certificate, so it may run in every pinned engine.
export const loopbackReview=project.startsWith('maps-review-')&&/^https:\/\/localhost:\d+$/.test(origin??'');
export const phone=process.env.MAPS_LIVE_TEST_PHONE!,authority='https://identity.local/maps';
if(!/^9000[0-9]{6}$/.test(phone))throw Error('Use the runner-owned synthetic account');
export const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
export async function command(args:string[],includeStderr=false){
 try{
  const output=await runFile('docker',args,{timeout:15000,maxBuffer:65536});
  return (includeStderr?output.stdout+'\n'+output.stderr:output.stdout).trim();
 }
 catch{throw Error('Owned Docker fixture operation failed');}
}
export async function sql(input:string){
 await new Promise<void>((done,fail)=>{
  const child=spawn('docker',['exec','-i',container('database'),'psql','-X','-q','-v','ON_ERROR_STOP=1','-U','maps_bootstrap','-d','maps'],{stdio:['pipe','ignore','ignore']});
  const timer=setTimeout(()=>{child.kill('SIGTERM');fail(Error('Owned spatial fixture operation timed out'));},15000);
  child.on('error',()=>{clearTimeout(timer);fail(Error('Owned spatial fixture unavailable'));});
  child.on('exit',code=>{clearTimeout(timer);code===0?done():fail(Error('Owned spatial fixture operation refused'));});
  child.stdin.on('error',()=>{});child.stdin.end(input);
 });
}
export async function scalar(input:string){
 return command(['exec',container('database'),'psql','-X','-At','-v','ON_ERROR_STOP=1','-U','maps_bootstrap','-d','maps','-c',input]);
}
export async function identityFault(action:'pause'|'unpause'){
 const service=container('identity');
 if(!project.startsWith('maps-review-')||
    await command(['inspect','--format','{{index .Config.Labels "com.docker.compose.project"}}',service])!==project||
    await command(['inspect','--format','{{index .Config.Labels "com.docker.compose.service"}}',service])!=='identity'){
  throw Error('Owned review Identity service required');
 }
 await command([action,service]);
 return await command(['inspect','--format','{{.State.Paused}}',service])==='true';
}
export async function fixtureOwner(){
 for(const service of ['database','identity-cache']){
  const label=await command(['inspect','--format','{{index .Config.Labels "com.docker.compose.project"}}',container(service)]);
  if(label!==project)throw Error('Local synthetic fixture ownership mismatch');
 }
 const config=JSON.parse(await readFile(path.join(root,'.tools/local-identity/private/java-adapter.json'),'utf8'));
 const localReview=project.startsWith('maps-review-')&&(origin==='https://maps-review.test'||loopbackReview);
 if(config.public_origin!==origin||!localReview&&!/^https:\/\/[a-z0-9-]+\.trycloudflare\.com$/.test(origin))throw Error('Local preview origin mismatch');
}
export async function terrainAdmission(enabled:boolean){
 const volume=project+'_edge_secrets';
 if(await command(['volume','inspect','--format','{{index .Labels "com.docker.compose.project"}}',volume])!==project)throw Error('Owned terrain volume required');
 const image=await command(['inspect','--format','{{.Image}}',container('database')]);
 await command(['run','--rm','--network','none','--user','0','--label','maps.local.feature=terrain-fault','--mount','type=volume,src='+volume+',dst=/target','--entrypoint','/bin/sh',image,'-c',enabled?'test -e /target/terrain/config.off && mv /target/terrain/config.off /target/terrain/config.json':'test ! -e /target/terrain/config.off && mv /target/terrain/config.json /target/terrain/config.off']);
}
// Labels of the shared labouffe sign-in screen (@labouffe/ui), which Maps renders.
export const PHONE_LABEL='PHONE NUMBER',CODE_LABEL='ENTER SECURE CODE';
export async function signIn(page:Page,phoneNumber=phone){
 if(!/^9000[0-9]{6}$/.test(phoneNumber))throw Error('Owned synthetic phone required');
 await page.getByRole('button',{name:'Sign in',exact:true}).click();
 await page.getByLabel(PHONE_LABEL,{exact:true}).fill(phoneNumber);
 await page.getByRole('button',{name:'Send One-Time OTP',exact:true}).click();
 await expect(page.getByLabel(CODE_LABEL,{exact:true})).toBeVisible();
 let code=await command(['exec',container('identity-cache'),'redis-cli','--raw','GET','OTP:'+phoneNumber+':LOGIN']);
 if(!/^[0-9]{6}$/.test(code))throw Error('Owned synthetic code unavailable');
 try{
  await page.getByLabel(CODE_LABEL,{exact:true}).fill(code);code='';
  await page.getByRole('button',{name:'Verify & Secure Log In',exact:true}).click();
 }catch{throw Error('Rendered synthetic sign-in submission failed');}
 finally{code='';const field=page.getByLabel(CODE_LABEL,{exact:true});if(await field.count())await field.fill('').catch(()=>{});}
 await expect(page.getByRole('button',{name:'Sign out',exact:true})).toBeVisible();
}
export async function session(context:BrowserContext){
 const response=await context.request.get(origin+'/api/v1/maps-session/session');
 if(!response.ok())throw Error('Current session unavailable');
 return await response.json();
}
export async function logout(context:BrowserContext){
 const value=await session(context);
 if(value.authenticated){
  const response=await context.request.post(origin+'/api/v1/maps-session/logout',{data:'',headers:{Origin:origin,'X-CSRF-Token':value.csrf,'Content-Length':'0'}});
  if(!response.ok())throw Error('Owned test session cleanup failed');
 }
}
