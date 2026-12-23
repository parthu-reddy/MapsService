import {test,expect} from '@playwright/test';
import {readFile} from 'node:fs/promises';
import {createHmac} from 'node:crypto';
import {openLevel} from '../shell';
const fixturePath=process.env.MAPS_IDENTITY_BROWSER_FIXTURE;
if(!fixturePath)throw Error('Use python3 scripts/e2e/identity.py');
const fixture=JSON.parse(await readFile(fixturePath,'utf8'));
function otp(secret:string){const count=Buffer.alloc(8);count.writeBigUInt64BE(BigInt(Math.floor(Date.now()/30000)));const sum=createHmac('sha1',secret).update(count).digest();const at=sum[sum.length-1]&15;return String((sum.readUInt32BE(at)&0x7fffffff)%1000000).padStart(6,'0');}
for(const identity of ['viewer','publisher']){
 test(`${identity} signs in through provider and signs out`,async({page,context},info)=>{
  const person=fixture.browser_users[info.project.name][identity];
  const consoleEvents:string[]=[];const requests:{path:string;status:number}[]=[];
  page.on('pageerror',()=>consoleEvents.push('pageerror'));
  page.on('response',response=>{const url=new URL(response.url());requests.push({path:url.pathname.includes('/api/v1/auth/')?url.pathname.split('/').at(-1)!:'asset-or-provider',status:response.status()});});
  await page.goto(fixture.origin+fixture.base);
  // No release is published for this fixture, so the shell says there is no map; sign-in works without one.
  await expect(page.getByRole('status',{name:'Map status'})).toHaveText('The map is not available right now. Try again in a moment.');
  await openLevel(page,'account');await page.getByRole('button',{name:'Sign in',exact:true}).click();
  await expect(page.getByRole('textbox',{name:'Username',exact:true})).toBeVisible();
  await page.getByRole('textbox',{name:'Username',exact:true}).fill(person.username);
  await page.getByLabel('Password',{exact:true}).fill(fixture.password);
  await page.getByRole('button',{name:'Sign In',exact:true}).click();
  if(identity==='publisher'){
   await expect(page.getByRole('textbox',{name:'One-time code',exact:true})).toBeVisible();
   // Until the real OTP challenge completes, the BFF has no authenticated state.
   const before=await context.request.get(fixture.origin+fixture.base+'api/v1/auth/session');
   expect((await before.json()).authenticated).toBe(false);
   // Avoid submitting a freshly generated code across a provider step boundary.
   // This bounded wait happens before the first submission; acceptance retries stay off.
   const remaining=30000-(Date.now()%30000);
   if(remaining<8000)await new Promise(resolve=>setTimeout(resolve,remaining+150));
   await page.getByRole('textbox',{name:'One-time code',exact:true}).fill(otp(person.otp_secret));
   await page.getByRole('button',{name:'Sign In',exact:true}).click();
  }
  await openLevel(page,'account');await expect(page.getByRole('button',{name:'Sign out',exact:true})).toBeVisible();
  expect(page.url()===fixture.origin+fixture.base).toBe(true);
  const projection=await context.request.get(fixture.origin+fixture.base+'api/v1/auth/session');
  const session=await projection.json();expect(session.subject===person.subject).toBe(true);expect(session.mfa).toBe(identity==='publisher');
  expect(await page.evaluate(()=>({local:Object.keys(localStorage),session:Object.keys(sessionStorage)}))).toEqual({local:[],session:[]});
  const appCookies=(await context.cookies()).filter(c=>c.name==='__Secure-maps_session');
  expect(appCookies.length).toBe(1);expect(appCookies.every(c=>c.secure&&c.httpOnly&&c.sameSite==='Lax'&&c.path===fixture.base)).toBe(true);
  await page.screenshot({path:info.outputPath('signed-in.png'),fullPage:true});
  await page.getByRole('button',{name:'Sign out',exact:true}).click();
  await expect(page.getByRole('button',{name:'Sign in',exact:true})).toBeVisible();
  const loggedOut=await context.request.get(fixture.origin+fixture.base+'api/v1/auth/session');expect((await loggedOut.json()).authenticated).toBe(false);
  expect(consoleEvents).toEqual([]);
  await info.attach('redacted-console-network',{body:JSON.stringify({consoleEvents,requests}),contentType:'application/json'});
 });
}
