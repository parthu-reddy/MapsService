import type {components} from './api-schema';
import {boundedResponse} from './net/read-bounded';
import {mapsIdentity,sessionEndpoint,localMark,signOutMark,persistSignOutMark,listenSignOutMark,signOutFinished} from './auth-lifecycle';
import {backFromSignIn,goToSignIn,quietSignIn,type Outcome} from './quiet-sign-in';
import {validateScopes} from './scopes';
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
/** A visitor's map comes first: the question to the app waits for it, but not longer than this. */
export const DRAWING_MS=4000;
/** The least time between two questions to the app, and after one that failed. */
export const QUIET_MS=15000,QUIET_AGAIN_MS=60000;
/** A third of the 15 minutes for which Maps knows somebody without asking the app. */
export const RENEW_MS=5*60000;
/** How often a visitor's page asks an app that does not answer, before it waits for the tab to be shown again. */
export const QUIET_TRIES=3;
const SESSION_ENDED='Your session ended or changed. Private content is hidden. Unsaved area drafts stay only in this tab for the same account; to keep one, sign in again in a new tab. Signing in from this tab leaves the page and discards unsaved work.';
const ACCOUNT_CHANGED='A different account signed in. Previous account draft discarded and the earlier account\'s private content cleared.';
const CHECKING='Private content is hidden while your sign-in is checked. Unsaved work is kept in this tab.';
const NOT_CHECKED='Private content is hidden because your sign-in could not be checked. It is tried again. Unsaved work is held only in this tab.';
const STILL_NOBODY='You are not signed in yet. If you did sign in, allow cookies for labouffe.in and press “Sign in” again.';
const STILL_UNKNOWN='Your sign-in could not be checked, because labouffe.in did not answer. Try again in a minute.';
const SIGNED_OUT='Signed out. Private content is hidden.',SIGNING_OUT='Signed out here. Account sign-out is pending.';
const SIGN_OUT_UNCONFIRMED='Private content is hidden. Server sign out could not be confirmed; try signing out again when the connection returns.';
const pause=(ms:number,signal:AbortSignal)=>new Promise<void>((done,fail)=>{const timer=setTimeout(done,ms);signal.addEventListener('abort',()=>{clearTimeout(timer);fail(signal.reason);},{once:true});});
// A visible, responsive document clears within 8 seconds (5s poll + 3s deadline).
// Hidden documents clear immediately; suspended processes cannot promise timers.
export class SessionController {
 private mark=localMark();
 /** The mark was found in the browser, so when it is gone there, another tab has finished that sign-out. */
 private kept=false;
 /** What the mark of a sign-out would name now. */
 private ref='';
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
 // The quiet sign-in: whether one is due, whether the map has been drawn, and when the next may be.
 private wanted=true;
 private drawn=false;
 private quietAt=0;
 private asking=false;
 private failures=0;
 /** How often the server said that nobody is signed in on Maps. */
 private visits=0;
 private renewAt=0;
 /** The session ended and nobody knows yet who is signed in to the app: the work is hidden and kept. */
 private waiting=false;
 private givenUp=false;
 /** Said to a visitor who came back from the sign-in page, until something else happens. */
 private notice='';
 /** How the last session of this tab ended. It is said again when the tab is shown again. */
 private ended='';
 subscribe=(listener:()=>void)=>{this.listeners.add(listener);return ()=>{this.listeners.delete(listener);};};
 getSnapshot=()=>this.snapshot;
 mutationProof(){const s=this.snapshot.session;if(this.mark||!s?.authenticated||typeof s.csrf!=='string'||s.csrf.length!==43)throw Error('Sign in again before saving.');return s.csrf;}
 /** Somebody signed out here and the server has not confirmed it. */
 leaving(){return !!this.mark;}
 /** Goes to the app's sign-in page. A sign-out that is not finished is finished first, or the page would end the new one. */
 async signIn(){
  if(this.mark)await Promise.race([this.finishSignOut(),new Promise(done=>setTimeout(done,CHECK_TIMEOUT_MS))]);
  goToSignIn();
 }
 /** The map is on the screen, so the page has time for the question who this is. */
 mapDrawn(){if(this.drawn)return;this.drawn=true;if(this.wanted||this.mark)void this.refresh();}
 private quietDue(){return mapsIdentity&&this.drawn&&performance.now()>=this.quietAt&&document.visibilityState==='visible'&&navigator.onLine!==false;}
 /** One question at a time, with one deadline. Whatever happens in between, such as a sign-out, makes its answer void. */
 private async quiet(session:Session):Promise<Outcome|null>{
  const id=++this.refreshID,controller=new AbortController();this.refreshController?.abort();this.refreshController=controller;
  const timer=setTimeout(()=>controller.abort(),CHECK_TIMEOUT_MS);this.asking=true;
  try{
   const outcome=await quietSignIn(session,controller.signal);
   if(id!==this.refreshID)return null;
   this.wanted=outcome==='failed'&&++this.failures<QUIET_TRIES;this.quietAt=performance.now()+(outcome==='failed'||outcome==='signing_out'?QUIET_AGAIN_MS:QUIET_MS);
   return outcome;
  }finally{clearTimeout(timer);this.asking=false;if(id===this.refreshID)this.refreshController=null;}
 }
 private async visitor(session:Session){
  this.visits++;
  const held=this.account!==null&&!this.givenUp;
  if(held&&!mapsIdentity){this.giveUp(session);return;}
  if(held){
   if(!this.waiting){this.waiting=true;this.wanted=true;this.quietAt=0;this.clear(CHECKING);this.publish({session:null,checking:true});}
  }else{
   this.publish({session,checking:this.wanted&&this.snapshot.checking&&mapsIdentity&&session.available});
   this.publish({message:this.notice||this.ended});
  }
  if(!(this.wanted||held)||!this.quietDue())return;
  let outcome=await this.quiet(session),lost=false;
  if(outcome===null)return;
  const back=backFromSignIn();
  if(outcome==='signed_in'){
   const before=this.visits;this.notice='';await this.refresh();
   if(this.visits===before||this.mark)return;
   // Maps took the pass and does not know this browser a moment later, as when it keeps no cookie.
   outcome='failed';lost=true;this.quietAt=performance.now()+QUIET_AGAIN_MS;
  }
  if(held){
   if(outcome==='failed')this.publish({session,checking:false,message:NOT_CHECKED});else this.giveUp(session);
   return;
  }
  if(back)this.notice=outcome==='nobody'||lost?STILL_NOBODY:outcome==='failed'?STILL_UNKNOWN:'';
  this.publish({checking:false,...(back&&this.notice?{message:this.notice}:{})});
 }
 /** The app said that nobody is signed in, so what was begun here is let go as after any end of a session. */
 private giveUp(session:Session){this.waiting=false;this.givenUp=true;this.ended=SESSION_ENDED;this.clear(SESSION_ENDED,'authority_changed');this.publish({session,checking:false});}
 // Keeps somebody signed in who has the page open. The next check reads the result, also of a refusal.
 // `now` is the server's: with a slow clock here the end would never seem near.
 private async renew(session:Session,now:number){
  if(!mapsIdentity||document.visibilityState!=='visible'||performance.now()<this.renewAt||Date.parse(session.expires_at!)-now>RENEW_MS)return;
  this.renewAt=performance.now()+QUIET_MS;
  try{await fetch(endpoint+'refresh',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'X-CSRF-Token':session.csrf!},signal:AbortSignal.timeout(CHECK_TIMEOUT_MS)});}catch{/* tried again while there is time */}
 }
 private rememberAccount(session:Session){
  const account=session.authority+'\n'+session.subject;
  if(this.account!==null&&this.account!==account){this.clear(ACCOUNT_CHANGED,'account_changed');this.account=account;this.givenUp=this.waiting=false;return true;}
  this.account=account;this.givenUp=this.waiting=false;return false;
 }
 private publish(next:Partial<Snapshot>){this.snapshot={...this.snapshot,...next};for(const listener of this.listeners)listener();}
 clear(message:string,reason:PrivateClearReason='authority_unavailable'){
  for(const controller of this.pending)controller.abort();this.pending.clear();
  for(const scope of this.scopes)scope.clear(reason);
  this.publish({generation:this.snapshot.generation+1,message});
 }
 register(scope:Scope){this.scopes.add(scope);return ()=>{this.scopes.delete(scope);};}
 async refresh(){
  if(this.asking)return;
  const stored=await signOutMark();
  if(stored){this.mark=stored;this.kept=true;}
  else if(this.kept&&!this.logoutPending){this.mark='';this.kept=false;this.ended=SIGNED_OUT;}
  if(this.mark){await this.followSignOut();return;}
  this.refreshController?.abort();
  const id=++this.refreshID,controller=new AbortController();this.refreshController=controller;
  const timer=setTimeout(()=>controller.abort(),CHECK_TIMEOUT_MS);
  let verified:Session|null=null;
  try{
   // One short retry inside the same deadline, so a brief refusal does not hide private
   // work while a real outage still clears within the documented bound.
   let response=await fetch(endpoint+'session',{credentials:'same-origin',cache:'no-store',signal:controller.signal});
   if(response.status===502||response.status===503||response.status===504||response.status===429){await pause(RETRY_MS,controller.signal);response=await fetch(endpoint+'session',{credentials:'same-origin',cache:'no-store',signal:controller.signal});}
   if(!response.ok)throw Error('unavailable');
   const value:unknown=JSON.parse(await boundedResponse(response,controller.signal,16384));
   if(typeof value!=='object'||value===null)throw Error('invalid');
   const s=value as Session;
   if(typeof s.available!=='boolean'||typeof s.authenticated!=='boolean'||typeof s.mfa!=='boolean'||s.authenticated&&(!s.available||typeof s.subject!=='string'||!s.subject||typeof s.csrf!=='string'||!s.csrf||!Number.isFinite(Date.parse(s.expires_at??''))))throw Error('invalid');
   if(id!==this.refreshID)return;
   if(s.authenticated)this.rememberAccount(s);
   const now=Date.parse(response.headers.get('date')??'')||Date.now();
   if(!s.authenticated){clearTimeout(timer);await this.visitor(s);return;}
   this.ref=s.sign_out_ref??'';this.wanted=false;this.failures=0;this.notice=this.ended='';
   verified=s;this.publish({session:s,checking:false});
   await validateScopes(this.scopes,controller.signal);
   if(id===this.refreshID){this.publish({message:''});void this.renew(s,now);}
  }catch{
   if(id===this.refreshID){controller.abort();this.clear('Private content is hidden because access could not be verified. Check your connection and try again. Unsaved work is held only in this tab.',unverified());this.publish({session:verified,checking:false});}
  }finally{clearTimeout(timer);if(id===this.refreshID)this.refreshController=null;}
 }
 /** While the mark of a sign-out stands, this browser is signed out here whatever a server says, and the page sees to it that
  * the session also ends at the app. Nothing here can restore access. */
 private async followSignOut(){
  // This page did not hear of the sign-out, as one that slept in the browser's back store: it ends here too.
  // An answer that is still on its way must not sign the person in again.
  ++this.refreshID;this.refreshController?.abort();
  if(this.snapshot.session?.authenticated||this.waiting){this.waiting=false;this.givenUp=true;this.clear(SIGN_OUT_UNCONFIRMED,'signed_out');this.publish({session:null});}
  if(!this.snapshot.session?.csrf)this.publish({session:{available:true,authenticated:false,mfa:false},checking:false});
  const id=this.refreshID,superseded=()=>id!==this.refreshID||this.logoutPending;
  try{
   const state=await this.signOutStatus();
   if(superseded())return;
   if(state==='confirmed')await this.signOutDone();
   else if(state==='repeated')this.publish({message:SIGNING_OUT});
   else if(this.quietDue())await this.finishSignOut(state);
   else this.publish({message:SIGN_OUT_UNCONFIRMED});
  }catch{if(!superseded())this.publish({message:SIGN_OUT_UNCONFIRMED});}
 }
 /** `open`: the server never heard of it. `gone`: it has no record of this browser any more. */
 private async signOutStatus():Promise<'confirmed'|'repeated'|'open'|'gone'>{
  await persistSignOutMark(this.mark); // the server reads from the cookie which session is meant
  const signal=AbortSignal.timeout(CHECK_TIMEOUT_MS),response=await fetch(endpoint+'logout-status',{credentials:'same-origin',cache:'no-store',signal});
  if(response.status===401||response.status===403)return 'gone';
  if(!response.ok)throw Error('status unavailable');
  const value=JSON.parse(await boundedResponse(response,signal,16384));
  return value.local_invalidated!==true?'open':value.upstream_revoked===true?'confirmed':'repeated';
 }
 private async signOutDone(){signOutFinished();await persistSignOutMark('');this.mark='';this.signedOut();}
 private signedOut(){this.ended=SIGNED_OUT;this.publish({message:SIGNED_OUT});}
 /** Ends the session with the record that the server has, or else with a pass of the app: the record ends 15 minutes after
  * the page was last open, and the app's session lives on. */
 private async finishSignOut(state?:'confirmed'|'repeated'|'open'|'gone'){
  if(this.asking||this.logoutPending)return;
  const mark=this.mark;this.quietAt=performance.now()+QUIET_AGAIN_MS;
  try{
   state??=await this.signOutStatus();
   if(state==='open'){await this.sendLogout('');return;}
   if(state==='confirmed'){await this.signOutDone();return;}
   if(state==='repeated')return;
   const signal=AbortSignal.timeout(CHECK_TIMEOUT_MS),response=await fetch(endpoint+'session',{credentials:'same-origin',cache:'no-store',signal});
   if(!response.ok)throw Error('unavailable');
   const outcome=await this.quiet(JSON.parse(await boundedResponse(response,signal,16384)) as Session);
   if(outcome===null||this.mark!==mark)return;
   if(outcome==='failed')throw Error('unavailable');
   if(outcome==='signing_out'){this.publish({message:SIGNING_OUT});return;}
   await this.signOutDone();
   // Somebody signed in to the app anew since then.
   if(outcome==='signed_in')await this.refresh();
  }catch{if(this.mark===mark)this.publish({message:SIGN_OUT_UNCONFIRMED});}
 }
 private async sendLogout(csrf:string){
  if(mapsIdentity&&!csrf){const proof=await fetch(endpoint+'logout-proof',{method:'POST',credentials:'same-origin',cache:'no-store',signal:AbortSignal.timeout(CHECK_TIMEOUT_MS)});if(!proof.ok)throw Error('Sign-out unavailable');const value=await proof.json();csrf=typeof value.csrf==='string'?value.csrf:'';}
  const response=await fetch(endpoint+'logout',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'X-CSRF-Token':csrf},signal:AbortSignal.timeout(CHECK_TIMEOUT_MS)});
  if(!response.ok)throw Error('logout unavailable');
  if(mapsIdentity){const value=await response.json();if(value.local_invalidated!==true)throw Error('Local sign-out unavailable');if(value.upstream_revoked===true)await this.signOutDone();else this.publish({message:SIGNING_OUT});}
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
  const csrf=this.snapshot.session?.authenticated?this.snapshot.session.csrf??'':'';
  if(mapsIdentity)this.mark=this.mark||this.ref||'unknown';
  this.waiting=false;this.givenUp=true;this.notice='';this.ended=SIGNED_OUT;
  ++this.refreshID;this.refreshController?.abort();this.clear('Signed out. Private content is hidden; unsaved work is held only in this tab.','signed_out');this.publish({session:null,checking:false});
  this.logoutPending=true;
  try{
   await persistSignOutMark(this.mark);this.kept=await signOutMark()===this.mark;
   await this.sendLogout(csrf);
   this.publish({session:{available:true,authenticated:false,mfa:false}});
  }catch{this.publish({message:SIGN_OUT_UNCONFIRMED});}finally{this.logoutPending=false;this.quietAt=0;}
 }
 start(){
  const unwatch=watchPageLeaving();
  const close=(message:string)=>{this.givenUp=true;this.waiting=false;++this.refreshID;this.refreshController?.abort();this.clear(message,'signed_out');this.publish({session:{available:true,authenticated:false,mfa:false},checking:false});};
  const unlisten=listenSignOutMark(()=>{const mark=localMark();
   if(mark){if(this.logoutPending||mark===this.mark)return;this.mark=mark;close(SIGNING_OUT);}
   // The sign-out is finished, or somebody signed in again. The server still decides this tab's session.
   else if(this.mark&&!this.logoutPending){this.mark='';void this.refresh();}
  },()=>{if(this.logoutPending)return;if(this.snapshot.session?.authenticated||this.waiting)close(SIGNED_OUT);this.signedOut();if(!this.mark)void this.refresh();});
  const drawing=setTimeout(()=>this.mapDrawn(),DRAWING_MS);
  void this.refresh();const interval=setInterval(()=>{if(document.visibilityState==='visible')void this.refresh();},REFRESH_MS);
  // Somebody may have signed in to the app meanwhile, in another tab.
  const look=()=>{this.wanted=true;this.failures=0;void this.refresh();};
  const visibility=()=>{if(document.visibilityState==='hidden'){++this.refreshID;this.refreshController?.abort();this.clear('Private content is hidden while this tab is inactive. Check access to reopen it.','inactive');}else look();};
  const offline=()=>{++this.refreshID;this.refreshController?.abort();this.clear('Private content is hidden while offline. Unsaved work is held only in this tab.','offline');this.publish({session:null,checking:false});};
  const online=()=>{this.quietAt=0;look();};
  // The first showing is the opening of the page, which has asked already.
  const shown=(event:PageTransitionEvent)=>{if(event?.persisted)look();else void this.refresh();};
  document.addEventListener('visibilitychange',visibility);window.addEventListener('offline',offline);window.addEventListener('online',online);window.addEventListener('pageshow',shown);
  return ()=>{unwatch();unlisten();clearInterval(interval);++this.refreshID;this.refreshController?.abort();for(const c of this.pending)c.abort();document.removeEventListener('visibilitychange',visibility);window.removeEventListener('offline',offline);window.removeEventListener('online',online);window.removeEventListener('pageshow',shown);clearTimeout(drawing);};
 }
}
