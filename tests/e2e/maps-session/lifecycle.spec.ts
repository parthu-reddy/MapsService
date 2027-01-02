import {test,expect,type BrowserContext,type Page} from '@playwright/test';
// The page's sign-in and sign-out in a real browser. Both servers are answered for here, by the rules of java_relay.go and
// of the app; tests/map/quiet-sign-in.test.mjs has every case, and this has what only a browser can show.
const origin=process.env.MAPS_SESSION_ORIGIN!;
if(!origin)throw Error('Use scripts/e2e/maps_session.py');
const base=process.env.MAPS_SESSION_BASE??'/',APP='https://labouffe.in';
const subject='11111111-1111-4111-8111-111111111111',csrf='c'.repeat(43),visitorCSRF='v'.repeat(43),challenge='h'.repeat(43),pass='p'.repeat(43),ref='r'.repeat(43);
async function fixture(context:BrowserContext){
 const state={app:false,signedIn:false,upstream:true,hold:false,held:0,release:()=>{},passes:[] as unknown[],logins:[] as unknown[],failLogout:false,proofCalls:0,logoutCalls:0,left:false};
 const barrier=new Promise<void>(done=>state.release=done);
 await context.route(url=>url.origin===APP,async route=>{
  const request=route.request(),path=new URL(request.url()).pathname;
  const allowed={'Access-Control-Allow-Origin':origin,'Access-Control-Allow-Credentials':'true','Access-Control-Allow-Headers':'content-type','Access-Control-Allow-Methods':'POST'};
  if(request.method()==='OPTIONS'){await route.fulfill({status:204,headers:allowed});return;}
  if(path==='/login'){await route.fulfill({contentType:'text/html',body:'<title>Sign in to labouffe</title>'});return;}
  state.passes.push(request.postDataJSON());
  await route.fulfill({status:200,contentType:'application/json',headers:allowed,body:JSON.stringify({success:true,message:'',data:state.app?{signedIn:true,pass}:{signedIn:false}})});
 });
 await context.route(url=>url.origin===origin&&url.pathname.includes('/api/v1/'),async route=>{
  const request=route.request(),name=new URL(request.url()).pathname.split('/').at(-1),headers=await request.allHeaders();
  let value:unknown={},status=200;
  // WebKit interception omits Cookie even from allHeaders; inspect the actual jar.
  const mark=(await context.cookies(request.url())).find(c=>/^__Host-maps-signout-[0-9a-f]{8}$/.test(c.name))?.value??'';
  if(!request.url().includes('/maps-session/'))value={note:'PRIVATE-DATA-A'};
  else if(name==='session'){
   const signedIn=state.signedIn&&!mark;
   value={available:true,authenticated:signedIn,mfa:false,...(signedIn?{csrf,sign_out_ref:ref,authority:'https://identity.test',subject,expires_at:new Date(Date.now()+900000).toISOString()}:{csrf:visitorCSRF,challenge})};
   if(state.hold){state.held++;await barrier;}
  }else if(name==='login'){
   state.logins.push({...request.postDataJSON(),csrf:headers['x-csrf-token']});
   if(mark===ref){status=409;value={code:'SIGNED_OUT'};}else{state.signedIn=true;value={signed_in:true};}
  }else if(name==='logout'){
   state.logoutCalls++;
   if(state.failLogout){state.failLogout=false;await route.abort('failed');return;}
   if(headers['x-csrf-token']!==csrf){status=403;value={code:'FORBIDDEN'};}
   else{state.signedIn=false;state.left=true;if(state.upstream)state.app=false;value={local_invalidated:true,upstream_revoked:state.upstream};}
  }else if(!state.signedIn&&!state.left)status=401;
  else if(name==='logout-status')value={local_invalidated:state.left,upstream_revoked:state.left&&state.upstream};
  else if(name==='logout-proof'){state.proofCalls++;value={csrf};}
  try{await route.fulfill({status,contentType:'application/json',headers:{'Cache-Control':'no-store'},body:JSON.stringify(value)});}catch{/* Page closure cancels held requests. */}
 });
 return state;
}
const button=(page:Page,name:string)=>page.getByRole('button',{name,exact:true});
test('somebody who is signed in to the app is signed in on Maps without a press, and nothing of it stays in the page',async({page,context})=>{
 const state=await fixture(context);state.app=true;await page.goto(origin+base);
 await expect(button(page,'Sign out')).toBeVisible({timeout:10000});
 expect(state.passes).toEqual([{challenge}]);expect(state.logins).toEqual([{pass,csrf:visitorCSRF}]);
 const storage=await page.evaluate(()=>({url:location.href,local:{...localStorage},session:{...sessionStorage},cookie:document.cookie}));
 expect(storage.url).toBe(origin+base);expect(JSON.stringify(storage)).not.toMatch(/p{43}|h{43}|c{43}|v{43}/);
});
test('"Sign in" leads to the app and back',async({page,context})=>{
 const state=await fixture(context);await page.goto(origin+base);
 await expect.poll(()=>state.passes.length,{timeout:10000}).toBe(1);await expect(page.locator('.account-notice')).toHaveCount(0);
 await button(page,'Sign in').click();await page.waitForURL(APP+'/login?for=maps');
 state.app=true;await page.goto(origin+base);await expect(button(page,'Sign out')).toBeVisible({timeout:10000});
});
test('logout defeats a late positive check across tabs and reload',async({page,context})=>{
 const state=await fixture(context);state.app=true;state.upstream=false;await page.goto(origin+base);
 await expect(button(page,'Sign out')).toBeVisible({timeout:10000});
 await button(page,'Load private preview').click();await expect(page.getByRole('region',{name:'Private preview'})).toContainText('PRIVATE-DATA-A');
 const other=await context.newPage();await other.goto(origin+base);await expect(button(other,'Sign out')).toBeVisible();
 state.hold=true;await page.evaluate(()=>window.dispatchEvent(new PageTransitionEvent('pageshow')));await expect.poll(()=>state.held).toBeGreaterThan(0);
 await button(page,'Sign out').click();
 await expect(page.getByRole('region',{name:'Private preview'})).toHaveCount(0);
 await expect(button(other,'Sign out')).toHaveCount(0);
 state.release();state.hold=false;await page.reload();
 await expect(button(page,'Sign in')).toBeVisible();
 await expect(page.getByText('Account sign-out is pending.',{exact:false})).toBeVisible();
 state.upstream=true;state.app=false;await button(page,'Check account').click();
 await expect(page.getByText('Signed out. Private content is hidden.',{exact:true})).toBeVisible();
 await expect(button(page,'Load private preview')).toBeDisabled();
 await expect(other.getByText('Signed out. Private content is hidden.',{exact:true})).toBeVisible({timeout:10000});
});
test('"Retry sign out" ends a session whose sign-out did not arrive',async({page,context})=>{
 const state=await fixture(context);state.app=true;await page.goto(origin+base);
 await expect(button(page,'Sign out')).toBeVisible({timeout:10000});
 state.failLogout=true;await button(page,'Sign out').click();
 await expect(page.getByText('Server sign out could not be confirmed',{exact:false})).toBeVisible();
 await button(page,'Retry sign out').click();
 await expect(page.getByText('Signed out. Private content is hidden.',{exact:true})).toBeVisible();
 expect(state.proofCalls).toBe(1);expect(state.logoutCalls).toBe(2);expect(state.app).toBe(false);
 await expect(button(page,'Retry sign out')).toHaveCount(0);
});
