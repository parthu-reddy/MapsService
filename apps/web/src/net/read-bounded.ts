/** The one place that reads an answer's stream. It counts the bytes as they arrive: a check of the finished text would first
 * hold an oversized or endless answer in memory. However it ends, the stream is cancelled unless it was read to its end. */
async function read(response:Response,limit:number,refused:(why:'empty'|'long')=>Error,take:(chunk:Uint8Array)=>void,signal?:AbortSignal):Promise<number>{
 const reader=response.body?.getReader();if(!reader)throw refused('empty');
 let complete=false,bytes=0;
 const cancel=()=>{void reader.cancel().catch(()=>{});};signal?.addEventListener('abort',cancel,{once:true});
 try{
  signal?.throwIfAborted();
  const declared=response.headers.get('Content-Length');if(declared!==null&&Number(declared)>limit)throw refused('long');
  for(;;){
   const {done,value}=await reader.read();signal?.throwIfAborted(); // a cancelled stream reads as one that ended
   if(done){complete=true;return bytes;}
   if((bytes+=value.length)>limit)throw refused('long');
   take(value);
  }
 }finally{signal?.removeEventListener('abort',cancel);if(!complete)cancel();reader.releaseLock();}
}
export async function boundedBytes(response:Response,limit:number,refused:(why:'empty'|'long')=>Error,signal?:AbortSignal):Promise<Uint8Array<ArrayBuffer>>{
 const chunks:Uint8Array[]=[],all=new Uint8Array(await read(response,limit,refused,chunk=>{chunks.push(chunk);},signal));
 let offset=0;for(const chunk of chunks){all.set(chunk,offset);offset+=chunk.length;}
 return all;
}
/** The same as text. Bytes that are not UTF-8 end it at once. */
export async function boundedResponse(response:Response,signal:AbortSignal,limit:number):Promise<string>{
 const decoder=new TextDecoder('utf-8',{fatal:true});let text='';
 await read(response,limit,why=>Error(why==='empty'?'The answer has no body.':'The answer exceeds its byte budget.'),chunk=>{text+=decoder.decode(chunk,{stream:true});},signal);
 return text+decoder.decode();
}
