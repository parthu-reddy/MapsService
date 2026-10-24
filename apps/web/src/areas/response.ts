// Bound bytes as they arrive. A late text-length check would retain the entire
// response, including an oversized or endless response from a failing upstream.
export async function boundedResponse(response:Response,signal:AbortSignal,limit:number):Promise<string>{
 const reader=response.body?.getReader();if(!reader)throw Error('Area validation returned no body.');
 let complete=false;const decoder=new TextDecoder('utf-8',{fatal:true});let bytes=0,text='';
 const aborted=()=>{void reader.cancel().catch(()=>{});};signal.addEventListener('abort',aborted,{once:true});
 try{
  if(signal.aborted)throw new DOMException('Aborted','AbortError');
  const declared=response.headers.get('Content-Length');if(declared!==null&&Number(declared)>limit)throw Error('Editor response exceeds byte budget.');
  for(;;){const {done,value}=await reader.read();if(signal.aborted)throw new DOMException('Aborted','AbortError');if(done){complete=true;return text+decoder.decode();}bytes+=value.byteLength;if(bytes>limit)throw Error('Editor response exceeds byte budget.');text+=decoder.decode(value,{stream:true});}
 }finally{signal.removeEventListener('abort',aborted);try{if(!complete)await reader.cancel();}finally{reader.releaseLock();}}
}
