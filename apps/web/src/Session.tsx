import {createContext,useContext,useEffect,useRef,useState,useSyncExternalStore,type ReactNode} from 'react';
import type {components} from './api-schema';
type Session=components['schemas']['BrowserSession'];
type Snapshot={session:Session|null;message:string;checking:boolean;generation:number};
export type PrivateClearReason='inactive'|'offline'|'authority_changed'|'authority_unavailable'|'signed_out';
type Scope={validate:(signal:AbortSignal)=>Promise<void>;clear:(reason:PrivateClearReason)=>void};
const endpoint=import.meta.env.BASE_URL+'api/v1/auth/';
export const REFRESH_MS=5000;
export const CHECK_TIMEOUT_MS=3000;
// A visible, responsive document clears within 8 seconds (5s poll + 3s deadline).
// Hidden documents clear immediately; suspended processes cannot promise timers.
export class SessionController {
 private snapshot:Snapshot={session:null,message:'',checking:true,generation:0};
 private listeners=new Set<()=>void>();
 private scopes=new Set<Scope>();
 private pending=new Set<AbortController>();
 private refreshController:AbortController|null=null;
 private refreshID=0;
 subscribe=(listener:()=>void)=>{this.listeners.add(listener);return ()=>{this.listeners.delete(listener);};};
 getSnapshot=()=>this.snapshot;
 private publish(next:Partial<Snapshot>){this.snapshot={...this.snapshot,...next};for(const listener of this.listeners)listener();}
 clear(message:string,reason:PrivateClearReason='authority_unavailable'){
  for(const controller of this.pending)controller.abort();this.pending.clear();
  for(const scope of this.scopes)scope.clear(reason);
  this.publish({generation:this.snapshot.generation+1,message});
 }
 register(scope:Scope){this.scopes.add(scope);return ()=>{this.scopes.delete(scope);};}
 async refresh(){
  this.refreshController?.abort();
  const id=++this.refreshID,controller=new AbortController();this.refreshController=controller;
  const timer=setTimeout(()=>controller.abort(),CHECK_TIMEOUT_MS);
  const before=this.snapshot.session;let verified:Session|null=null;
  try{
   const response=await fetch(endpoint+'session',{credentials:'same-origin',cache:'no-store',signal:controller.signal});
   if(!response.ok)throw Error('unavailable');
   const value:unknown=await response.json();
   if(typeof value!=='object'||value===null)throw Error('invalid');
   const s=value as Session;
   if(typeof s.available!=='boolean'||typeof s.authenticated!=='boolean'||typeof s.mfa!=='boolean'||s.authenticated&&(!s.available||typeof s.subject!=='string'||!s.subject||typeof s.csrf!=='string'||!s.csrf||!Number.isFinite(Date.parse(s.expires_at??''))||Date.parse(s.expires_at!)<=Date.now()))throw Error('invalid');
   if(id!==this.refreshID)return;
   if(before?.authenticated&&(!s.authenticated||before.subject!==s.subject))this.clear('Your session ended or changed. Sign in again to continue. Signing in again reloads this page and discards unsaved work.','authority_changed');
   verified=s;this.publish({session:s,checking:false});
   if(!s.authenticated&&!before?.authenticated)this.publish({message:''});
   if(s.authenticated){
    await Promise.all([...this.scopes].map(scope=>scope.validate(controller.signal)));
    if(id===this.refreshID)this.publish({message:''});
   }
  }catch{
   if(id===this.refreshID){this.clear('Private content is hidden because access could not be verified. Check your connection and try again. Unsaved work is held only in this tab.');this.publish({session:verified,checking:false});}
  }finally{clearTimeout(timer);if(id===this.refreshID)this.refreshController=null;}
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
  }catch(error){if(generation===this.snapshot.generation)this.clear('Private content is hidden because access could not be verified. Unsaved work is held only in this tab.');throw error;}
  finally{clearTimeout(timer);this.pending.delete(controller);}
 }
 async logout(){
  const csrf=this.snapshot.session?.csrf??'';
  ++this.refreshID;this.refreshController?.abort();this.clear('Signed out. Private content is hidden; unsaved work is held only in this tab.','signed_out');this.publish({session:null,checking:false});
  try{
   const response=await fetch(endpoint+'logout',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'X-CSRF-Token':csrf},signal:AbortSignal.timeout(CHECK_TIMEOUT_MS)});
   if(!response.ok)throw Error('logout unavailable');
   this.publish({session:{available:true,authenticated:false,mfa:false}});
  }catch{this.publish({message:'Private content is hidden. Server sign out could not be confirmed; try signing out again when the connection returns.'});}
 }
 start(){
  void this.refresh();const interval=setInterval(()=>{if(document.visibilityState==='visible')void this.refresh();},REFRESH_MS);
  const visibility=()=>{if(document.visibilityState==='hidden'){++this.refreshID;this.refreshController?.abort();this.clear('Private content is hidden while this tab is inactive. Check access to reopen it.','inactive');}else void this.refresh();};
  const offline=()=>{++this.refreshID;this.refreshController?.abort();this.clear('Private content is hidden while offline. Unsaved work is held only in this tab.','offline');this.publish({session:null,checking:false});};
  const online=()=>void this.refresh();
  document.addEventListener('visibilitychange',visibility);window.addEventListener('offline',offline);window.addEventListener('online',online);window.addEventListener('pageshow',online);
  return ()=>{clearInterval(interval);++this.refreshID;this.refreshController?.abort();for(const c of this.pending)c.abort();document.removeEventListener('visibilitychange',visibility);window.removeEventListener('offline',offline);window.removeEventListener('online',online);window.removeEventListener('pageshow',online);};
 }
}
const Context=createContext<SessionController|null>(null);
export function SessionProvider({children}:{children:ReactNode}){
 const [controller]=useState(()=>new SessionController());useEffect(()=>controller.start(),[controller]);
 return <Context.Provider value={controller}>{children}</Context.Provider>;
}
export function useSession(){const controller=useContext(Context);if(!controller)throw Error('SessionProvider required');return {controller,...useSyncExternalStore(controller.subscribe,controller.getSnapshot)};}

// Keep one registration for the component lifetime while its callbacks follow
// the current selection. A delayed validation must still fence its own result.
export function usePrivateScope(scope:Scope,projection:'metadata_inspection'|'saved_route'|'saved_area'|'metadata_editor'|'road_section'|'private_boundaries'|'route_save'='metadata_inspection'){
 const {controller}=useSession(),latest=useRef(scope);latest.current=scope;
 useEffect(()=>controller.register({clear:reason=>latest.current.clear(reason),validate:async signal=>{
  const started=performance.now(),run=crypto.randomUUID();
  try{await latest.current.validate(signal);}catch(error){console.info(JSON.stringify({operation:'private_projection',stage:'revalidate',projection,run_id:run,elapsed_ms:Math.max(0,Math.round(performance.now()-started)),error_kind:signal.aborted?'cancelled':'access_unavailable'}));throw error;}
 }}),[controller,projection]);
 return controller;
}
