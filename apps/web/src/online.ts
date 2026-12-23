/** Public requests wait while the browser knows it has no connection, and go on when it is back. Only questions that
 * change nothing (search, PIN codes, directions) use this: a save must never be sent later, unseen. */
export const offline=()=>typeof navigator!=='undefined'&&navigator.onLine===false;

/** Resolves when the connection is back; rejects when the visitor has moved on. */
function connected(signal?:AbortSignal|null){
 return new Promise<void>((resolve,reject)=>{
  const end=()=>{window.removeEventListener('online',back);signal?.removeEventListener('abort',left);};
  const back=()=>{end();resolve();},left=()=>{end();reject(new DOMException('Request cancelled','AbortError'));};
  if(signal?.aborted){left();return;}
  window.addEventListener('online',back);signal?.addEventListener('abort',left);
 });
}

/** Sends when there is a connection, and again when it was lost on the way. Any other failure is the caller's. */
export async function sendOnline<T>(send:()=>Promise<T>,signal?:AbortSignal|null):Promise<T>{
 for(;;){
  if(offline())await connected(signal);
  try{return await send();}
  catch(error){if(signal?.aborted||!offline())throw error;}
 }
}

/** A time limit that does not run while there is no connection: it starts afresh when the connection is back. Returns its end. */
export function onlineTimeout(run:()=>void,ms:number):()=>void{
 let timer:ReturnType<typeof setTimeout>|undefined;
 const end=()=>{clearTimeout(timer);if(typeof window!=='undefined'){window.removeEventListener('online',start);window.removeEventListener('offline',hold);}};
 const start=()=>{clearTimeout(timer);timer=setTimeout(()=>{end();run();},ms);},hold=()=>clearTimeout(timer);
 if(typeof window!=='undefined'){window.addEventListener('online',start);window.addEventListener('offline',hold);}
 if(!offline())start();
 return end;
}
