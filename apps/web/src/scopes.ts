export async function abortable<T>(work:Promise<T>,signal:AbortSignal):Promise<T>{
 signal.throwIfAborted();let abort!:()=>void;
 const cancelled=new Promise<never>((_,reject)=>{abort=()=>reject(new DOMException('Request cancelled','AbortError'));signal.addEventListener('abort',abort,{once:true});});
 try{return await Promise.race([work,cancelled]);}finally{signal.removeEventListener('abort',abort);}
}

// A callback that ignores cancellation remains counted until it really settles.
// Repeated polling cannot create another four abandoned callbacks each cycle.
const executing=new Set<Promise<void>>();
export async function validateScopes<T extends {validate:(signal:AbortSignal)=>Promise<void>}>(scopes:Iterable<T>,signal:AbortSignal){
 const queue=[...scopes];if(queue.length>32)throw Error('Private access checks are unavailable.');let next=0;
 await Promise.all(Array.from({length:Math.min(4,queue.length)},async()=>{
  while(next<queue.length){
   signal.throwIfAborted();if(executing.size>=4)throw Error('Private access checks are still completing.');
   const scope=queue[next++],work=Promise.resolve().then(()=>{signal.throwIfAborted();return scope.validate(signal);});
   executing.add(work);void work.then(()=>executing.delete(work),()=>executing.delete(work));
   await abortable(work,signal);
  }
 }));
}
