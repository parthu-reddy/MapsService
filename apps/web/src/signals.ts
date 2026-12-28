/** Aborts when the first of these signals does, with its reason. In place of AbortSignal.any, whose signal WebKit can collect
 * while a request still waits on it: a cancel or a time limit then never arrives (6 of 100 in Safari's engine, 28 December
 * 2026). Here each source holds the combined signal by a listener, and lets go of it once any of them has aborted. */
export function anySignal(sources:readonly AbortSignal[]):AbortSignal{
 const own=new AbortController(),{signal}=own;
 for(const source of sources){
  if(source.aborted){own.abort(source.reason);break;}
  source.addEventListener('abort',()=>own.abort(source.reason),{once:true,signal});
 }
 return signal;
}
