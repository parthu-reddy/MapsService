// A part of the page that arrives in its own chunk. A chunk that cannot be loaded replaces only that part, with a
// retry, so the map and every other panel stay. No JSX here, so node --test can exercise it directly.
import {Component,Suspense,createElement,lazy,useRef,useState,type ComponentType,type ReactNode} from 'react';

class ChunkError extends Error{}
/** Catches a chunk that did not load. Any other error keeps travelling up, as it did before the part had its own chunk. */
export class LoadBoundary extends Component<{failed:(retry:()=>void)=>ReactNode;retry:()=>void;children?:ReactNode},{error:unknown}>{
 state:{error:unknown}={error:null};
 static getDerivedStateFromError(error:unknown){return {error};}
 render(){
  const {error}=this.state;
  if(!error)return this.props.children;
  if(!(error instanceof ChunkError))throw error;
  return this.props.failed(this.props.retry);
 }
}

/** `loaded` gives the component when its chunk has already arrived. It is then drawn at once: React holds back content for
 * 300 ms after it has shown a fallback, even one that was needed for no time at all. */
export function lazyLoad<P extends object>(load:()=>Promise<ComponentType<P>>,failed:(retry:()=>void)=>ReactNode,fallback:(props:P)=>ReactNode=()=>null,loaded:()=>ComponentType<P>|null=()=>null){
 // React keeps a rejected import for good, so a retry needs a new one.
 const request=()=>lazy(async()=>{
  const started=performance.now();
  try{return {default:await load() as ComponentType<object>};}
  catch{
   console.info(JSON.stringify({operation:'web_chunk',stage:'load',run_id:crypto.randomUUID(),elapsed_ms:Math.max(0,Math.round(performance.now()-started)),error_kind:'unavailable'}));
   throw new ChunkError('chunk_unavailable');
  }
 });
 let Loaded=request();
 return function LazyPanel(props:P){
  const [Present]=useState(loaded),[attempt,setAttempt]=useState(0);
  const retry=()=>{Loaded=request();setAttempt(n=>n+1);};
  if(Present)return createElement(Present,props);
  return createElement(LoadBoundary,{key:attempt,failed,retry},createElement(Suspense,{fallback:fallback(props)},createElement(Loaded,props)));
 };
}

/** True from the first time `wanted` is: a panel that has been needed stays loaded, with its state. */
export function useOnceNeeded(wanted:()=>boolean):boolean{
 const needed=useRef(false);
 needed.current||=wanted();
 return needed.current;
}
