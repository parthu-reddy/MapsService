import {test as base,type Browser,type BrowserContext} from '@playwright/test';
// Signs a synthetic person in to the app and hands them to Maps, as the two sites do it in a browser. Maps reads no code of
// its own. scripts/performance/app_sign_in.py is the same for Python.
//
// The review stack runs the app's own IdentityService as `identity-app`. Every browser context of `test` reaches it under the
// app's real address, so the page under test is the built one, and no test reaches the real labouffe.in.
export const APP='https://labouffe.in';
const COOKIE='__Host-labouffe-session',PASS='/api/v1/auth/maps-pass';
/** What the stack gives: the address of its `identity-app`, and the code that it would have sent to a phone. */
export type Stack={origin:string;app:()=>Promise<string>;code:(phone:string)=>Promise<string>};
type Answer={status:number;cookie:string;data:Record<string,unknown>;text:string};

/** The app's sign-in cookie of each browser context. */
const signedIn=new WeakMap<BrowserContext,string>();
async function ask(stack:Stack,path:string,origin:string,cookie:string,body:string):Promise<Answer>{
 const response=await fetch(await stack.app()+path,{method:'POST',headers:{Origin:origin,'Content-Type':'application/json',...(cookie?{Cookie:COOKIE+'='+cookie}:{})},body,signal:AbortSignal.timeout(15000)});
 const text=await response.text();let data={};
 try{data=(JSON.parse(text) as {data?:Record<string,unknown>}).data??{};}catch{/* its status says enough */}
 const set=response.headers.getSetCookie().map(line=>line.split(';',1)[0]).find(pair=>pair.startsWith(COOKIE+'='));
 return {status:response.status,cookie:set?.slice(COOKIE.length+1)??'',data,text};
}
/** Signs in to the app in this browser. A session that the browser had ends with it, as on the real site. */
export async function signInToApp(stack:Stack,context:BrowserContext,phone:string){
 const before=signedIn.get(context)??'';
 const sent=await ask(stack,'/api/v1/auth/otp',APP,'',JSON.stringify({phoneNumber:phone}));
 if(sent.status!==200)throw Error('The app refused a code: '+sent.status);
 const otp=await stack.code(phone);
 if(!/^[0-9]{6}$/.test(otp))throw Error('Owned synthetic code unavailable');
 const answer=await ask(stack,'/api/v1/auth/session',APP,before,JSON.stringify({phoneNumber:phone,otp,deviceInfo:'Maps browser test',os:'test',browser:'tool'}));
 if(answer.status!==200||!answer.cookie)throw Error('The app refused the sign-in: '+answer.status);
 signedIn.set(context,answer.cookie);
}
/** A pass for the person who is signed in to the app in this browser. `challenge` is from Maps' session answer. */
export async function mapsPass(stack:Stack,context:BrowserContext,challenge:string){
 const answer=await ask(stack,PASS,stack.origin,signedIn.get(context)??'',JSON.stringify({challenge}));
 if(answer.status!==200||answer.data.signedIn!==true||typeof answer.data.pass!=='string')throw Error('The app gave no pass: '+answer.status);
 return answer.data.pass;
}
const connected=new WeakSet<BrowserContext>();
async function connect(stack:Stack,context:BrowserContext){
 if(connected.has(context))return context;
 connected.add(context);
 await context.route(url=>url.origin===APP,async route=>{
  const request=route.request(),url=new URL(request.url());
  if(request.method()==='GET'&&url.pathname==='/login'&&url.search==='?for=maps'){await route.fulfill({contentType:'text/html',body:'<title>Sign in to labouffe</title><p>Stand-in for the sign-in page of the app.'});return;}
  const origin=request.headers().origin??'',allowed={'Access-Control-Allow-Origin':origin,'Access-Control-Allow-Credentials':'true','Access-Control-Allow-Headers':'content-type','Access-Control-Allow-Methods':'POST',Vary:'Origin'};
  if(url.pathname!==PASS||origin!==stack.origin){await route.abort('accessdenied');return;}
  if(request.method()==='OPTIONS'){await route.fulfill({status:204,headers:allowed});return;}
  try{
   const answer=await ask(stack,PASS,origin,signedIn.get(context)??'',request.postData()??'');
   await route.fulfill({status:answer.status,contentType:'application/json',headers:{...allowed,'Cache-Control':'no-store'},body:answer.text});
  }catch{await route.abort('failed').catch(()=>{});} // the stack is paused, or the page has gone
 });
 return context;
}
/** Playwright's `test`, with the app behind every context that a spec is given or opens. */
export const testWithApp=(stack:Stack)=>base.extend<object,{browser:Browser}>({
 browser:[async({browser},use)=>{
  const open=browser.newContext.bind(browser);
  browser.newContext=async options=>connect(stack,await open(options));
  try{await use(browser);}finally{browser.newContext=open;}
 },{scope:'worker'}],
 context:async({context},use)=>{await use(await connect(stack,context));},
});
