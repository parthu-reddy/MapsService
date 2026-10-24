import {test,expect,type Page} from '@playwright/test';
import {readFile} from 'node:fs/promises';
import {createHmac} from 'node:crypto';
const fixture=JSON.parse(await readFile(process.env.MAPS_IDENTITY_BROWSER_FIXTURE!,'utf8'));
const bound=8500;
function otp(secret:string){const c=Buffer.alloc(8);c.writeBigUInt64BE(BigInt(Math.floor(Date.now()/30000)));const s=createHmac('sha1',secret).update(c).digest(),at=s[s.length-1]&15;return String((s.readUInt32BE(at)&0x7fffffff)%1000000).padStart(6,'0');}
async function signIn(page:Page,person:{username:string;otp_secret:string},mfa=false){
 await page.getByRole('button',{name:'Sign in',exact:true}).click();await page.getByRole('textbox',{name:'Username',exact:true}).fill(person.username);await page.getByLabel('Password',{exact:true}).fill(fixture.password);await page.getByRole('button',{name:'Sign In',exact:true}).click();
 if(mfa){await expect(page.getByRole('textbox',{name:'One-time code',exact:true})).toBeVisible();const remaining=30000-Date.now()%30000;if(remaining<8000)await new Promise(r=>setTimeout(r,remaining+150));await page.getByRole('textbox',{name:'One-time code',exact:true}).fill(otp(person.otp_secret));await page.getByRole('button',{name:'Sign In',exact:true}).click();}
 await expect(page.getByRole('button',{name:'Sign out',exact:true})).toBeVisible();
}
test('expiry outage revoke and disabled account clear private preview and isolate draft',async({page,context},info)=>{
 const people=fixture.browser_users[info.project.name];
 const errors:string[]=[],network:{path:string;status:number}[]=[],timings:Record<string,number>={};
 page.on('pageerror',()=>errors.push('pageerror'));page.on('requestfailed',()=>network.push({path:'failed-request',status:0}));page.on('response',r=>{const u=new URL(r.url());network.push({path:u.pathname.startsWith(fixture.base+'api/')?u.pathname.replace(/[a-f0-9]{8}-[a-f0-9-]{27,}/g,'resource'):'asset-or-provider',status:r.status()});});
 const privatePreview=page.getByRole('region',{name:'Private preview'});
 const load=async()=>{await page.getByRole('button',{name:'Load private preview',exact:true}).click();await expect(privatePreview).toContainText('PRIVATE_CANARY');await expect(privatePreview).toContainText('Private tile');};
 const fault=async(command:string)=>{await page.getByRole('button',{name:command,exact:true}).click();await expect(page.getByText('Applied '+command,{exact:true})).toBeVisible();};
 const cleared=async(name:string,started:number)=>{await expect(privatePreview).toBeHidden({timeout:bound});timings[name]=Date.now()-started;expect(timings[name]).toBeLessThan(bound);};
 const publicAvailable=async()=>{await page.getByRole('button',{name:'Check public fixture'}).click();await expect(page.getByLabel('Public fixture')).toHaveText('PUBLIC_FIXTURE');};
 try{
 await page.goto(fixture.origin+fixture.base);await signIn(page,people.viewer);await load();
 await page.getByRole('textbox',{name:'Unsaved draft'}).fill('PRIVATE_DRAFT_CANARY');
 let offline=Date.now();await context.setOffline(true);await cleared('offline',offline);await context.setOffline(false);await expect(page.getByRole('button',{name:'Load private preview'})).toBeEnabled({timeout:bound});await load();await expect(page.getByRole('textbox',{name:'Unsaved draft'})).toHaveValue('PRIVATE_DRAFT_CANARY');
 let started=Date.now();await fault('expire');await cleared('expiry',started);await expect(page.getByRole('button',{name:'Sign in',exact:true})).toBeVisible();await publicAvailable();
 await page.screenshot({path:info.outputPath('expired-private-cleared.png'),fullPage:true});
 await signIn(page,people.viewer);await load();
 // Full-page provider navigation discards tab memory. Recovered sessions must
 // not claim durable draft recovery across reloads.
 await expect(page.getByRole('textbox',{name:'Unsaved draft'})).toHaveValue('');
 await page.getByRole('textbox',{name:'Unsaved draft'}).fill('MEMORY_DRAFT_CANARY');
 started=Date.now();await fault('break-policy');await cleared('outage',started);await publicAvailable();await expect(page.getByText(/Unsaved work is held only in this tab/).first()).toBeVisible();
 await fault('restore-policy');await expect(page.getByRole('button',{name:'Load private preview'})).toBeEnabled({timeout:bound});await load();await expect(page.getByRole('textbox',{name:'Unsaved draft'})).toHaveValue('MEMORY_DRAFT_CANARY');
 // A real authorized response is delayed in the owned test transport. It must
 // never repopulate private state after access is cleared.
 let release!:()=>void;const held=new Promise<void>(r=>release=r);let captured!:()=>void;const got=new Promise<void>(r=>captured=r);let delayed=false;
 await page.route('**/api/v1/resources/'+people.viewer.subject,async route=>{if(delayed){await route.continue();return;}delayed=true;const response=await route.fetch();captured();await held;try{await route.fulfill({response});}catch{/* aborted stale request */}});
 await page.getByRole('button',{name:'Load private preview'}).click();await got;
 started=Date.now();await fault('revoke');await cleared('revocation',started);expect((await context.request.get(fixture.origin+fixture.base+'api/v1/resources/'+people.viewer.subject)).status()).toBe(404);release();await page.unrouteAll({behavior:'wait'});
 await expect(privatePreview).toBeHidden();await publicAvailable();
 await expect(page.getByRole('button',{name:'Sign out',exact:true})).toBeVisible();await page.getByRole('button',{name:'Sign out',exact:true}).click();await expect(page.getByRole('button',{name:'Sign in',exact:true})).toBeVisible();
 // BFF sign-out and provider SSO are separate. End the provider session using
 // its rendered confirmation before switching actors; do not inject cookies.
 await page.goto(fixture.issuer+'/protocol/openid-connect/logout');await page.getByRole('button',{name:'Logout',exact:true}).click();await page.goto(fixture.origin+fixture.base);await signIn(page,people.publisher,true);await load();await expect(page.getByRole('textbox',{name:'Unsaved draft'})).toHaveValue('');
 started=Date.now();await fault('disable');await cleared('disabled',started);await expect(page.getByRole('button',{name:'Sign in',exact:true})).toBeVisible();await publicAvailable();
 expect(await page.evaluate(()=>({local:Object.keys(localStorage),session:Object.keys(sessionStorage)}))).toEqual({local:[],session:[]});expect(page.url()).toBe(fixture.origin+fixture.base);expect(errors).toEqual([]);
 await page.screenshot({path:info.outputPath('disabled-private-cleared.png'),fullPage:true});
 }finally{await info.attach('redacted-recovery-evidence',{body:JSON.stringify({errors,network,timings,bound_ms:bound,automatic_retries:0}),contentType:'application/json'});}
});
