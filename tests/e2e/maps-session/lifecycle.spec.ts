import {test,expect,type BrowserContext} from '@playwright/test';
const origin=process.env.MAPS_SESSION_ORIGIN!;
if(!origin)throw Error('Use scripts/e2e/maps_session.py');
const base=process.env.MAPS_SESSION_BASE??'/';
const subject='11111111-1111-4111-8111-111111111111',csrf='c'.repeat(43),loginCSRF='l'.repeat(43);
async function fixture(context:BrowserContext){
 const state={signedIn:false,upstream:false,limit:false,hold:false,held:0,release:()=>{},loginBodies:[] as Record<string,string>[],sessionCalls:0,failLogout:false,proofCalls:0,logoutCalls:0,loginBinding:loginCSRF};
 let release:()=>void=()=>{};const barrier=new Promise<void>(done=>release=done);state.release=release;
 await context.route('**/api/v1/**',async route=>{
  const path=new URL(route.request().url()).pathname.slice(base.length-1),name=path.split('/').at(-1);
  const headers=await route.request().allHeaders();
  let value:unknown={};let status=200;
  if(path.startsWith('/api/v1/maps-session/')){
   if(name==='session'){
    // WebKit interception omits Cookie even from allHeaders; inspect the actual jar.
    const cookies=await context.cookies(route.request().url());
    state.sessionCalls++;const signedIn=state.signedIn&&!cookies.some(c=>/^__Host-maps-signout-[0-9a-f]{8}$/.test(c.name)&&c.value==='1');
    value={available:true,authenticated:signedIn,mfa:false,csrf:signedIn?csrf:state.loginBinding,...(signedIn?{authority:'https://identity.test',subject,expires_at:new Date(Date.now()+60000).toISOString()}:{})};
    if(state.hold){state.held++;await barrier;}
   }else if(name==='otp'){
    status=headers['x-csrf-token']===state.loginBinding?200:403;value=status===200?{sent:true}:{code:'FORBIDDEN'};
   }
   else if(name==='login'){
    const body=route.request().postDataJSON() as Record<string,string>;state.loginBodies.push(body);
    if(state.limit&&!body.replace_session_id){status=409;value={code:'SESSION_LIMIT',sessions:[{id:'22222222-2222-4222-8222-222222222222',device:'Other browser',os:'',browser:''}]};}
    else{state.signedIn=true;value={signed_in:true};}
   }else if(name==='logout'){
    state.logoutCalls++;
    if(state.failLogout){state.failLogout=false;await route.abort('failed');return;}
    if(headers['x-csrf-token']!==csrf){status=403;value={code:'FORBIDDEN'};}
    else value={local_invalidated:true,upstream_revoked:state.upstream};
   }
   else if(name==='logout-status')value={local_invalidated:true,upstream_revoked:state.upstream};
   else if(name==='logout-proof'){state.proofCalls++;value={csrf};}else value={active:true};
  }else value={note:'PRIVATE-DATA-A'};
  try{await route.fulfill({status,contentType:'application/json',headers:{'Cache-Control':'no-store'},body:JSON.stringify(value)});}catch{/* Page closure cancels held requests. */}
 });
 return state;
}
// The sign-in screen is labouffe's own (@labouffe/ui); these are its labels.
const PHONE='PHONE NUMBER',CODE='ENTER SECURE CODE',SEND='Send One-Time OTP',VERIFY='Verify & Secure Log In';
async function requestCode(page:import('@playwright/test').Page){
 await page.getByRole('button',{name:'Sign in',exact:true}).click();
 await expect(page.getByRole('dialog',{name:'Sign in'})).toBeVisible();
 await page.getByLabel(PHONE,{exact:true}).fill('9000000001');await page.getByRole('button',{name:SEND,exact:true}).click();
}
async function signIn(page:import('@playwright/test').Page){
 await requestCode(page);
 await page.getByLabel(CODE,{exact:true}).fill('123456');await page.getByRole('button',{name:VERIFY,exact:true}).click();
}
test('in-context OTP and explicit session replacement expose no credential',async({page,context})=>{
 const state=await fixture(context);state.limit=true;await page.goto(origin+base);
 await signIn(page);await expect(page.getByText('Session Limit Reached',{exact:true})).toBeVisible();
 await page.getByRole('button',{name:/^Replace Other browser\b/}).click();await expect(page.getByRole('button',{name:'Sign out',exact:true})).toBeVisible();
 expect(state.loginBodies).toHaveLength(2);expect(state.loginBodies[1].replace_session_id).toBe('22222222-2222-4222-8222-222222222222');
 const storage=await page.evaluate(()=>({url:location.href,local:{...localStorage},session:{...sessionStorage}}));
 expect(storage.url).toBe(origin+base);expect(storage.local).toEqual({});expect(storage.session).toEqual({});
 await expect(page.getByLabel(CODE,{exact:true})).toHaveCount(0);
});

test('requesting a new code renews an expired pre-login binding',async({page,context})=>{
 const state=await fixture(context);await page.goto(origin+base);
 await requestCode(page);
 await expect(page.getByLabel(CODE,{exact:true})).toBeVisible();
 state.loginBinding='r'.repeat(43);
 // One action: the shared screen's resend renews the binding, then requests the code with it.
 await page.getByRole('button',{name:'Resend SMS Code',exact:true}).click();
 await expect(page.getByLabel(CODE,{exact:true})).toBeVisible();
 await expect(page.getByRole('dialog',{name:'Sign in'}).getByRole('alert')).toHaveCount(0);
 expect(state.sessionCalls).toBeGreaterThanOrEqual(3);
 expect(state.loginBodies).toEqual([]);
});
test('logout defeats a late positive check across tabs and reload',async({page,context})=>{
 const state=await fixture(context);await page.goto(origin+base);await signIn(page);
 await expect(page.getByRole('button',{name:'Sign out',exact:true})).toBeVisible();
 await page.getByRole('button',{name:'Load private preview'}).click();await expect(page.getByRole('region',{name:'Private preview'})).toContainText('PRIVATE-DATA-A');
 const other=await context.newPage();await other.goto(origin+base);await expect(other.getByRole('button',{name:'Sign out',exact:true})).toBeVisible();
 state.hold=true;await page.evaluate(()=>window.dispatchEvent(new Event('pageshow')));await expect.poll(()=>state.held).toBeGreaterThan(0);
 await page.getByRole('button',{name:'Sign out',exact:true}).click();
 await expect(page.getByRole('region',{name:'Private preview'})).toHaveCount(0);
 await expect(other.getByRole('button',{name:'Sign out',exact:true})).toHaveCount(0);
 state.release();state.hold=false;await page.reload();
 await expect(page.getByRole('button',{name:'Sign in',exact:true})).toBeVisible();
 await expect(page.getByText('Account sign-out is pending.',{exact:false})).toBeVisible();
 // The synthetic server still reports a live account. Only denial intent and
 // explicit local/upstream acknowledgements may drive this browser state.
 state.upstream=true;await page.getByRole('button',{name:'Check account'}).click();
 await expect(page.getByText('Signed out. Private content is hidden.',{exact:true})).toBeVisible();
 await expect(page.getByRole('button',{name:'Load private preview'})).toBeDisabled();
});

test('retry sign out recovers relay proof after cancelling a new sign-in',async({page,context})=>{
 const state=await fixture(context);await page.goto(origin+base);await signIn(page);
 await expect(page.getByRole('button',{name:'Sign out',exact:true})).toBeVisible();
 state.failLogout=true;
 await page.getByRole('button',{name:'Sign out',exact:true}).click();
 await expect(page.getByText('Server sign out could not be confirmed',{exact:false})).toBeVisible();
 await page.getByRole('button',{name:'Check account',exact:true}).click();
 await page.getByRole('button',{name:'Sign in',exact:true}).click();
 await expect(page.getByLabel(PHONE,{exact:true})).toBeVisible();
 await page.getByRole('button',{name:'Cancel',exact:true}).click();
 await expect(page.getByRole('dialog',{name:'Sign in'})).toHaveCount(0);
 state.upstream=true;
 await page.getByRole('button',{name:'Retry sign out',exact:true}).click();
 await expect(page.getByText('Signed out. Private content is hidden.',{exact:true})).toBeVisible();
 expect(state.proofCalls).toBe(1);expect(state.logoutCalls).toBe(2);
});

test('the sign-in sheet fits a phone-width screen, in labouffe\'s typeface served by Maps',async({page,context})=>{
 await fixture(context);await page.setViewportSize({width:375,height:740});
 const fonts:string[]=[];page.on('request',r=>{if(r.resourceType()==='font')fonts.push(r.url());});
 await page.goto(origin+base);
 await page.getByRole('button',{name:'Sign in',exact:true}).click();
 for(const target of [page.getByLabel(PHONE,{exact:true}),page.getByRole('button',{name:SEND,exact:true}),page.getByRole('button',{name:'Cancel',exact:true})]){
  const box=await target.boundingBox();expect(box).not.toBeNull();
  expect(box!.x).toBeGreaterThanOrEqual(0);expect(box!.x+box!.width).toBeLessThanOrEqual(375);
 }
 const overflow=await page.evaluate(()=>document.documentElement.scrollWidth-document.documentElement.clientWidth);
 expect(overflow).toBeLessThanOrEqual(0);
 const send=page.getByRole('button',{name:SEND,exact:true});
 expect(await send.evaluate(e=>getComputedStyle(e).fontFamily)).toMatch(/^"?Plus Jakarta Sans"?,/);
 await expect.poll(()=>page.evaluate(()=>[...document.fonts].some(f=>f.family.replace(/"/g,'')==='Plus Jakarta Sans'&&f.status==='loaded'))).toBe(true);
 expect(fonts.length).toBeGreaterThan(0);
 for(const url of fonts)expect(url.startsWith('data:')||new URL(url).origin===new URL(origin).origin).toBe(true);
});
