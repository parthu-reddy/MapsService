import type {components} from './api-schema';
import {boundedResponse} from './net/read-bounded';
import {sessionEndpoint} from './auth-lifecycle';
// Signs in on Maps without a press, when the person is signed in to the app at labouffe.in in this browser. The app gives
// this page a pass that works once, for one minute and only for the challenge that Maps gave this browser.
type Session=components['schemas']['BrowserSession'];
export const APP='https://labouffe.in';
/** Where the labouffe apps are, for the menu that both sites show. */
export const APPS={food:APP+'/customer',rides:APP+'/rides',services:APP+'/services',maps:import.meta.env.BASE_URL};
/** `nobody`: the app said so. `signed_out`: the pass was used to end the session that the person had left here, and
 * `signing_out` while that is still repeated. `failed`: nothing is known. */
export type Outcome='signed_in'|'nobody'|'signed_out'|'signing_out'|'failed';
const TEXT=/^[A-Za-z0-9_-]{43}$/;
async function ask(url:string,signal:AbortSignal,options:RequestInit={}){
 const response=await fetch(url,{credentials:'same-origin',cache:'no-store',...options,signal}),text=await boundedResponse(response,signal,16384);
 let value:Record<string,unknown>={};
 try{const read:unknown=JSON.parse(text);if(typeof read==='object'&&read)value=read as Record<string,unknown>;}catch{/* an answer without a body of ours: its status says enough */}
 return {status:response.status,ok:response.ok,value};
}
const post=(body:object,headers:Record<string,string>={})=>({method:'POST',headers:{'Content-Type':'application/json',...headers},body:JSON.stringify(body)});

/** One attempt. `session` is what Maps has just said about this browser. Never throws. */
export async function quietSignIn(session:Session,signal:AbortSignal):Promise<Outcome>{
 const started=performance.now();let stage='session',outcome:Outcome='failed',kind='';
 try{
  for(let attempt=0;attempt<2;attempt++){
   if(!session.available||!TEXT.test(session.challenge??'')||!TEXT.test(session.csrf??'')){kind='no_challenge';break;}
   stage='pass';const given=await ask(APP+'/api/v1/auth/maps-pass',signal,{...post({challenge:session.challenge}),credentials:'include'});
   if(!given.ok){kind='status_'+given.status;break;}
   // The app's answers all come in an envelope: {success, message, data}.
   const {signedIn,pass}=(given.value.data??{}) as {signedIn?:unknown;pass?:unknown};
   if(signedIn===false){outcome='nobody';break;}
   if(typeof pass!=='string'){kind='invalid';break;}
   stage='login';const login=await ask(sessionEndpoint+'login',signal,post({pass},{'X-CSRF-Token':session.csrf!}));
   if(login.ok&&login.value.signed_in===true){outcome='signed_in';break;}
   if(login.status===409&&login.value.code==='SIGNED_OUT'){outcome='signed_out';break;}
   if(login.status===409&&login.value.code==='SIGN_OUT_PENDING'){outcome='signing_out';break;}
   kind='status_'+login.status;
   if(login.status!==401&&login.status!==403)break;
   // Another tab signed in meanwhile, which also used up the challenge that both had.
   stage='session';const again=await ask(sessionEndpoint+'session',signal);
   if(!again.ok)break;
   session=again.value as unknown as Session;
   if(session.authenticated===true){outcome='signed_in';break;}
  }
 }catch(error){kind=signal.aborted?'stopped':error instanceof TypeError?'network':'invalid';}
 console.info(JSON.stringify({operation:'quiet_sign_in',stage,outcome,run_id:crypto.randomUUID(),elapsed_ms:Math.max(0,Math.round(performance.now()-started)),...(outcome==='failed'?{error_kind:kind}:{})}));
 return outcome;
}

// The way to the app's sign-in page and back. The open place and a typed booking wait in this tab.
const asked='maps.sign-in.v1:'+import.meta.env.BASE_URL;
export function goToSignIn(){
 try{sessionStorage.setItem(asked,'1');}catch{/* without storage nothing is said after the return */}
 location.assign(APP+'/login?for=maps');
}
/** Whether this tab comes back from there. Answers yes once. */
export function backFromSignIn(){try{const back=sessionStorage.getItem(asked)==='1';sessionStorage.removeItem(asked);return back;}catch{return false;}}
