import {createContext,useContext,useEffect,useRef,useState,useSyncExternalStore,type ReactNode} from 'react';
import {SessionController,type Scope} from './session-controller';
const Context=createContext<SessionController|null>(null);
export function SessionProvider({children,publicOnly=false}:{children:ReactNode;publicOnly?:boolean}){
 const [controller]=useState(()=>new SessionController());useEffect(()=>{if(!publicOnly)return controller.start();},[controller,publicOnly]);
 return <Context.Provider value={controller}>{children}</Context.Provider>;
}
export function useSession(){const controller=useContext(Context);if(!controller)throw Error('SessionProvider required');return {controller,...useSyncExternalStore(controller.subscribe,controller.getSnapshot)};}

// Keep one registration for the component lifetime while its callbacks follow
// the current selection. A delayed validation must still fence its own result.
export function usePrivateScope(scope:Scope,projection:'metadata_inspection'|'saved_route'|'saved_area'|'metadata_editor'|'road_section'|'private_boundaries'|'route_save'|'saved_places'|'service_booking'='metadata_inspection'){
 const {controller}=useSession(),latest=useRef(scope);latest.current=scope;
 useEffect(()=>controller.register({clear:reason=>latest.current.clear(reason),validate:async signal=>{
  const started=performance.now(),run=crypto.randomUUID();
  try{await latest.current.validate(signal);}catch(error){console.info(JSON.stringify({operation:'private_projection',stage:'revalidate',projection,run_id:run,elapsed_ms:Math.max(0,Math.round(performance.now()-started)),error_kind:signal.aborted?'cancelled':'access_unavailable'}));throw error;}
 }}),[controller,projection]);
 return controller;
}
