import type {components} from './api-schema';
import {boundedResponse} from './net/read-bounded';
import {mapsIdentity,sessionEndpoint,localIntent,hasSignOutIntent,persistSignOutIntent,listenSignOutIntent} from './auth-lifecycle';
import {validateScopes} from './scopes';
import {signInDevice} from './signin-device';
import {pageLeaving,watchPageLeaving} from './page-leaving';
type Session=components['schemas']['BrowserSession'];
type Snapshot={session:Session|null;message:string;checking:boolean;generation:number};
export type PrivateClearReason='inactive'|'offline'|'authority_changed'|'authority_unavailable'|'signed_out'|'account_changed';
// Reasons after which work begun under the earlier session must not be carried forward.
export const discardsAccountWork=(reason:PrivateClearReason)=>reason==='authority_changed'||reason==='signed_out'||reason==='account_changed';
export type Scope={validate:(signal:AbortSignal)=>Promise<void>;clear:(reason:PrivateClearReason)=>void};
// A check cut off by the page leaving hides private work like an inactive tab does: the reloaded page may restore the
// selection, and the server checks access to it again.
const unverified=():PrivateClearReason=>pageLeaving()?'inactive':'authority_unavailable';
const endpoint=sessionEndpoint;
export const REFRESH_MS=5000;
export const CHECK_TIMEOUT_MS=3000;
const RETRY_MS=400;
const SESSION_ENDED='Your session ended or changed. Private content is hidden. Unsaved area drafts stay only in this tab for the same account; to keep one, sign in again in a new tab. Signing in from this tab reloads it and discards unsaved work.';
const ACCOUNT_CHANGED='A different account signed in. Previous account draft discarded and the earlier account\'s private content cleared.';
const SIGN_OUT_UNCONFIRMED='Private content is hidden. Server sign out could not be confirmed; try signing out again when the connection returns.';
const pause=(ms:number,signal:AbortSignal)=>new Promise<void>((done,fail)=>{const timer=setTimeout(done,ms);signal.addEventListener('abort',()=>{clearTimeout(timer);fail(signal.reason);},{once:true});});
// A visible, responsive document clears within 8 seconds (5s poll + 3s deadline).
// Hidden documents clear immediately; suspended processes cannot promise timers.
export class SessionController {
 private signOutIntent=localIntent();
 private signingIn=false;
 private logoutPending=false;
 // The last account this tab held authority for. A later session for any other account
 // discards retained work, even after an expiry, sign-out or offline gap erased the snapshot.
 private account:string|null=null;
 private snapshot:Snapshot={session:null,message:'',checking:true,generation:0};
 private listeners=new Set<()=>void>();
 private scopes=new Set<Scope>();
 private pending=new Set<AbortController>();
 private refreshController:AbortController|null=null;
 private refreshID=0;
 private activityAt=0;
 private activityPending=false;
 subscribe=(listener:()=>void)=>{this.listeners.add(listener);return ()=>{this.listeners.delete(listener);};};
 getSnapshot=()=>this.snapshot;
 mutationProof(){const s=this.snapshot.session;if(this.signOutIntent||!s?.authenticated||typeof s.csrf!=='string'||s.csrf.length!==43)throw Error('Sign in again before saving.');return s.csrf;}
 // Starting a sign-in stays in this tab: it may be cancelled and revokes nothing, so
 // only an explicit sign-out or a completed login changes state shared across tabs.
 async beginSignIn(){
  ++this.refreshID;this.refreshController?.abort();this.signingIn=true;this.clear('Sign in to continue.','authority_changed');this.publish({session:{available:true,authenticated:false,mfa:false},checking:false});
  const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),CHECK_TIMEOUT_MS);
  try{const response=await fetch(endpoint+'session',{credentials:'same-origin',cache:'no-store',signal:controller.signal});
   const value=JSON.parse(await boundedResponse(response,controller.signal,16384)) as Session;
   if(!response.ok||!value.available||typeof value.csrf!=='string'||value.csrf.length!==43||value.authenticated&&this.signOutIntent)throw Error('Sign-in is temporarily unavailable.');
   // Another tab finished signing in first; this tab joins that session.
   if(value.authenticated){this.signingIn=false;this.rememberAccount(value);this.publish({session:value,message:''});return null;}
   this.publish({session:value});return value.csrf;
  }catch(error){this.signingIn=false;throw error;}finally{clearTimeout(timer);}
 }
 cancelSignIn(){this.signingIn=false;void this.refresh();}
 async signInOperation(operation:'otp'|'login',body:Record<string,string>){
  const csrf=this.snapshot.session?.csrf;if(!csrf||csrf.length!==43)throw Error('Start sign-in again.');
  const started=performance.now(),controller=new AbortController(),timer=setTimeout(()=>controller.abort(),CHECK_TIMEOUT_MS);
  let payload=operation==='login'?{...body,...signInDevice(typeof navigator==='undefined'?'':navigator.userAgent??'')}:body;
  try{for(let attempt=0;attempt<2;attempt++){const response=await fetch(endpoint+operation,{method:'POST',credentials:'same-origin',cache:'no-store',signal:controller.signal,
   headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:JSON.stringify(payload)});
   const value=JSON.parse(await boundedResponse(response,controller.signal,16384));
   if(attempt===0&&operation==='login'&&payload.replace_session_id&&response.status===404&&value.code==='SESSION_CHOICE_UNAVAILABLE'){
    // The selected session disappeared. Reuse the still-valid code to ask Java
    // for current choices; omitting a choice cannot revoke an existing session.
    const {replace_session_id,...withoutChoice}=payload;payload=withoutChoice;
    console.info(JSON.stringify({operation:'sign_in',stage:'session_choice',run_id:crypto.randomUUID(),elapsed_ms:Math.max(0,Math.round(performance.now()-started)),error_kind:'stale_choice'}));
    continue;
   }
   if(response.status===409&&value.code==='SESSION_LIMIT'&&Array.isArray(value.sessions)&&value.sessions.length<=16)return value as {code:'SESSION_LIMIT';sessions:{id:string;device:string;os:string;browser:string}[]};
   if(!response.ok||operation==='otp'&&value.sent!==true||operation==='login'&&value.signed_in!==true)throw Error(response.status===429?'Too many attempts. Try again later.':'Sign-in could not be confirmed. Resend the code and try again.');
   if(operation==='login'){await persistSignOutIntent(false);this.signOutIntent=false;this.signingIn=false;location.assign(import.meta.env.BASE_URL);}
   return null;
  }throw Error('Sign-in could not be confirmed. Try again.');}finally{clearTimeout(timer);}
 }
 private rememberAccount(session:Session){
  const account=session.authority+'\n'+session.subject;
  if(this.account!==null&&this.account!==account){this.clear(ACCOUNT_CHANGED,'account_changed');this.account=account;return true;}
  this.account=account;return false;
 }
 private publish(next:Partial<Snapshot>){this.snapshot={...this.snapshot,...next};for(const listener of this.listeners)listener();}
 clear(message:string,reason:PrivateClearReason='authority_unavailable'){
  for(const controller of this.pending)controller.abort();this.pending.clear();
  for(const scope of this.scopes)scope.clear(reason);
  this.publish({generation:this.snapshot.generation+1,message});
 }
 register(scope:Scope){this.scopes.add(scope);return ()=>{this.scopes.delete(scope);};}
 async refresh(){
  if(this.signingIn)return;
  if(mapsIdentity&&(this.signOutIntent||await hasSignOutIntent())){
   this.signOutIntent=true;
   // This page did not hear of the sign-out, as one that slept in the browser's back store: it ends here too.
   // An answer that is still on its way must not sign the person in again.
   ++this.refreshID;this.refreshController?.abort();
   if(this.snapshot.session?.authenticated){this.clear('Signed out. Private content is hidden.','signed_out');this.publish({session:null});}
   if(!this.snapshot.session?.csrf)this.publish({session:{available:true,authenticated:false,mfa:false},checking:false});
   // Status cannot restore authority or erase sign-out intent, but it must keep an
   // unconfirmed sign-out visible across a reload so the user can retry it. A sign-out
   // started after this request supersedes its answer, however late that arrives.
   const id=this.refreshID,superseded=()=>id!==this.refreshID||this.logoutPending;
   try{const signal=AbortSignal.timeout(CHECK_TIMEOUT_MS),response=await fetch(endpoint+'logout-status',{credentials:'same-origin',cache:'no-store',signal});
    // 401: this browser holds no relay, so there is nothing left to sign out.
    if(superseded()||response.status===401||response.status===403)return;
    if(!response.ok)throw Error('status unavailable');
    const value=JSON.parse(await boundedResponse(response,signal,16384));
    if(superseded())return;
    if(value.local_invalidated!==true)throw Error('sign-out unconfirmed');
    this.publish({message:value.upstream_revoked===true?'Signed out. Private content is hidden.':'Signed out here. Account sign-out is pending.'});
   }catch{if(!superseded())this.publish({message:SIGN_OUT_UNCONFIRMED});}
   return;
  }
  this.refreshController?.abort();
  const id=++this.refreshID,controller=new AbortController();this.refreshController=controller;
  const timer=setTimeout(()=>controller.abort(),CHECK_TIMEOUT_MS);
  const before=this.snapshot.session;let verified:Session|null=null;
  try{
   // One short retry inside the same deadline, so a brief refusal does not hide private
   // work while a real outage still clears within the documented bound.
   let response=await fetch(endpoint+'session',{credentials:'same-origin',cache:'no-store',signal:controller.signal});
   if(response.status===502||response.status===503||response.status===504||response.status===429){await pause(RETRY_MS,controller.signal);response=await fetch(endpoint+'session',{credentials:'same-origin',cache:'no-store',signal:controller.signal});}
   if(!response.ok)throw Error('unavailable');
   const value:unknown=JSON.parse(await boundedResponse(response,controller.signal,16384));
   if(typeof value!=='object'||value===null)throw Error('invalid');
   const s=value as Session;
   if(typeof s.available!=='boolean'||typeof s.authenticated!=='boolean'||typeof s.mfa!=='boolean'||s.authenticated&&(!s.available||typeof s.subject!=='string'||!s.subject||typeof s.csrf!=='string'||!s.csrf||!Number.isFinite(Date.parse(s.expires_at??''))||Date.parse(s.expires_at!)<=Date.now()))throw Error('invalid');
   if(id!==this.refreshID)return;
   const accountChanged=s.authenticated&&this.rememberAccount(s);
   // Also after a check that failed in between: whose work is still there was only hidden until now.
   if(!accountChanged&&!s.authenticated&&(before?before.authenticated:this.account!==null))this.clear(SESSION_ENDED,'authority_changed');
   verified=s;this.publish({session:s,checking:false});
   // A tab that has never held an account has nothing to explain. Once an account was lost,
   // its notice (how to keep an unsaved draft) stays until a later authenticated check clears it.
   if(!s.authenticated&&!before?.authenticated&&this.account===null)this.publish({message:''});
   if(s.authenticated){
    await validateScopes(this.scopes,controller.signal);
    if(id===this.refreshID)this.publish({message:''});
   }
  }catch{
   if(id===this.refreshID){controller.abort();this.clear('Private content is hidden because access could not be verified. Check your connection and try again. Unsaved work is held only in this tab.',unverified());this.publish({session:verified,checking:false});}
  }finally{clearTimeout(timer);if(id===this.refreshID)this.refreshController=null;}
 }
 // Only a trusted user interaction reports activity. Status polling and resource
 // probes never extend server idle time. Failed activity cannot reopen a scope. Only
 // a definite denial closes private work here; any other failure leaves the decision
 // to the next current check, which fails closed on its own deadline.
 async noteActivity(){
  if(!mapsIdentity||this.activityPending||this.signOutIntent||!this.snapshot.session?.authenticated||performance.now()-this.activityAt<30000)return;
  this.activityPending=true;this.activityAt=performance.now();
  try{const signal=AbortSignal.timeout(CHECK_TIMEOUT_MS),generation=this.snapshot.generation;
   const response=await fetch(endpoint+'activity',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'X-CSRF-Token':this.mutationProof()},signal});
   if((response.status===401||response.status===403)&&generation===this.snapshot.generation){this.clear('Private content is hidden because access could not be verified.');this.publish({session:null});}
  }catch{/* The next current check decides availability; no local idle extension. */}finally{this.activityPending=false;}
 }
 // Owning adapters must read all private representations here and register a
 // current-resource probe plus synchronous map/search/form cleanup callback.
 async privateRead<T>(read:(signal:AbortSignal)=>Promise<T>):Promise<T>{
  if(document.visibilityState!=='visible'||!navigator.onLine){this.clear('Private content is hidden while this tab is inactive or offline.',!navigator.onLine?'offline':'inactive');throw Error('Private read requires an active online tab');}
  if(!this.snapshot.session?.authenticated)throw Error('Sign in required');
  const generation=this.snapshot.generation,controller=new AbortController();this.pending.add(controller);
  const timer=setTimeout(()=>controller.abort(),CHECK_TIMEOUT_MS);
  try{
   const value=await read(controller.signal);
   if(controller.signal.aborted||generation!==this.snapshot.generation)throw Error('stale private response');
   return value;
  }catch(error){if(generation===this.snapshot.generation)this.clear('Private content is hidden because access could not be verified. Unsaved work is held only in this tab.',unverified());throw error;}
  finally{clearTimeout(timer);this.pending.delete(controller);}
 }
 async logout(){
  // Anonymous session CSRF belongs to sign-in, not the retained logout relay.
  let csrf=this.snapshot.session?.authenticated?this.snapshot.session.csrf??'':'';
  if(mapsIdentity)this.signOutIntent=true;
  ++this.refreshID;this.refreshController?.abort();this.clear('Signed out. Private content is hidden; unsaved work is held only in this tab.','signed_out');this.publish({session:null,checking:false});
  this.logoutPending=true;
  try{
   await persistSignOutIntent(true);
   if(mapsIdentity&&!csrf){const proof=await fetch(endpoint+'logout-proof',{method:'POST',credentials:'same-origin',cache:'no-store',signal:AbortSignal.timeout(CHECK_TIMEOUT_MS)});if(!proof.ok)throw Error('Sign-out unavailable');const value=await proof.json();csrf=typeof value.csrf==='string'?value.csrf:'';}
   const response=await fetch(endpoint+'logout',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'X-CSRF-Token':csrf},signal:AbortSignal.timeout(CHECK_TIMEOUT_MS)});
   if(!response.ok)throw Error('logout unavailable');
   if(mapsIdentity){const value=await response.json();if(value.local_invalidated!==true)throw Error('Local sign-out unavailable');this.publish({message:value.upstream_revoked===true?'Signed out. Private content is hidden.':'Signed out here. Account sign-out is pending.'});}
   this.publish({session:{available:true,authenticated:false,mfa:false}});
  }catch{this.publish({message:SIGN_OUT_UNCONFIRMED});}finally{this.logoutPending=false;}
 }
 start(){
  const unwatch=watchPageLeaving();
  const unlisten=listenSignOutIntent(()=>{if(localIntent()){this.signOutIntent=true;++this.refreshID;this.refreshController?.abort();this.clear('Signed out. Private content is hidden.','signed_out');this.publish({session:{available:true,authenticated:false,mfa:false},checking:false});}
   // Only a completed login removes the flag. The server still decides this tab's session.
   else if(this.signOutIntent||this.signingIn){this.signOutIntent=false;this.signingIn=false;this.publish({message:''});void this.refresh();}});
  void this.refresh();const interval=setInterval(()=>{if(document.visibilityState==='visible')void this.refresh();},REFRESH_MS);
  const visibility=()=>{if(document.visibilityState==='hidden'){++this.refreshID;this.refreshController?.abort();this.clear('Private content is hidden while this tab is inactive. Check access to reopen it.','inactive');}else void this.refresh();};
  const offline=()=>{++this.refreshID;this.refreshController?.abort();this.clear('Private content is hidden while offline. Unsaved work is held only in this tab.','offline');this.publish({session:null,checking:false});};
  const online=()=>void this.refresh();
  const activity=(event:Event)=>{if(event.isTrusted&&document.visibilityState==='visible')void this.noteActivity();};
  window.addEventListener('pointerdown',activity);window.addEventListener('keydown',activity);
  document.addEventListener('visibilitychange',visibility);window.addEventListener('offline',offline);window.addEventListener('online',online);window.addEventListener('pageshow',online);
  return ()=>{unwatch();unlisten();clearInterval(interval);++this.refreshID;this.refreshController?.abort();for(const c of this.pending)c.abort();window.removeEventListener('pointerdown',activity);window.removeEventListener('keydown',activity);document.removeEventListener('visibilitychange',visibility);window.removeEventListener('offline',offline);window.removeEventListener('online',online);window.removeEventListener('pageshow',online);};
 }
}
