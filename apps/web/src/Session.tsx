import {createContext,useContext,useEffect,useRef,useState,useSyncExternalStore,type ReactNode} from 'react';
import {SessionController,type Scope} from './session-controller';

const emptySnapshot={session:null,message:'',checking:false,generation:0};
const fallbackController:SessionController={
 subscribe:()=>()=>{},
 getSnapshot:()=>emptySnapshot,
 mutationProof:()=>{throw Error('Sign in again before saving.');},
 refresh:async()=>{},
 logout:async()=>{},
 clear:()=>{},
 register:()=>()=>{},
 noteActivity:async()=>{},
 beginSignIn:async()=>null,
 cancelSignIn:()=>{},
 signInOperation:async()=>{},
 start:()=>()=>{},
 publish:()=>{},
} as unknown as SessionController;

const Context=createContext<SessionController>(fallbackController);

export function SessionProvider({children}:{children:ReactNode}){
 const [controller]=useState(()=>new SessionController());useEffect(()=>controller.start(),[controller]);
 return <Context.Provider value={controller}>{children}</Context.Provider>;
}

export function useSession(){
 const controller=useContext(Context);
 const snapshot=useSyncExternalStore(controller.subscribe,controller.getSnapshot);
 return {controller,...snapshot};
}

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
