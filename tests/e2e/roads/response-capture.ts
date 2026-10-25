// Serialized by Playwright into every document, including reloads/new pages.
// Keep this function self-contained: no imported runtime values in the browser.
export function installRoadCapture() {
 const observed=window as typeof window&{
  __mapsRoadCapture:(entry:unknown)=>Promise<void>;
  __mapsRoadCaptures:Set<Promise<Response>>;
 };
 const original=window.fetch.bind(window),pending=new Set<Promise<Response>>();
 observed.__mapsRoadCaptures=pending;
 const relevant=(url:string)=>['/api/v1/roads/','/api/v1/inspection/','/api/v1/road-metadata/'].some(p=>url.includes(p));
 window.fetch=(...args:Parameters<typeof original>)=>{
  const input=args[0],requestURL=new URL(input instanceof Request?input.url:String(input),location.href).href;
  if(!relevant(requestURL))return original(...args);
  const method=(args[1]?.method??(input instanceof Request?input.method:'GET')).toUpperCase();
  const task=(async()=>{
   const response=await original(...args),started=performance.now();
   const entry:{url:string;method:string;status:number;elapsed_ms:number;bytes:number;raw_body?:string;failure?:string}={url:response.url,method,status:response.status,elapsed_ms:0,bytes:0};
   try{
    const reader=response.clone().body?.getReader(),chunks:Uint8Array[]=[];
    if(reader){
     for(;;){
      const chunk=await reader.read();if(chunk.done)break;
      entry.bytes+=chunk.value.byteLength;
      // Bounded synthetic JSON observer; this is not an application body limit.
      if(entry.bytes>2*1024*1024){entry.failure='capture_size_limit';void reader.cancel().catch(()=>{});break;}
      chunks.push(chunk.value);
     }
    }
    if(!entry.failure){
     const bytes=new Uint8Array(entry.bytes);let offset=0;
     for(const chunk of chunks){bytes.set(chunk,offset);offset+=chunk.byteLength;}
     try{entry.raw_body=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(bytes);}catch{entry.failure='capture_invalid_utf8';}
    }
   }catch{entry.failure='capture_stream_read_failed';}
   entry.elapsed_ms=performance.now()-started;
   // Hand off before the caller can consume/navigate/close. The original is
   // returned unchanged, even when observation fails; the host audit then fails.
   // A broken sink must not turn an application success into a fetch failure.
   // The independent protocol/copy inventory makes a lost handoff fail audit.
   try{await observed.__mapsRoadCapture(entry);}catch{}
   return response;
  })();
  pending.add(task);void task.finally(()=>pending.delete(task)).catch(()=>{});
  return task;
 };
}

export function captureCompleteness(protocol:{key:string}[],copies:{key:string;raw_body?:string;failure?:string}[]){
 const expected=new Map<string,number>(),actual=new Map<string,number>();
 for(const r of protocol)expected.set(r.key,(expected.get(r.key)??0)+1);
 for(const r of copies)actual.set(r.key,(actual.get(r.key)??0)+1);
 const keys=new Set([...expected.keys(),...actual.keys()]);let missing=0,unexpected=0;
 for(const key of keys){const delta=(expected.get(key)??0)-(actual.get(key)??0);missing+=Math.max(0,delta);unexpected+=Math.max(0,-delta);}
 const failures=copies.filter(r=>r.failure||typeof r.raw_body!=='string').length;
 return {complete:missing===0&&unexpected===0&&failures===0,protocol_responses:protocol.length,captured_responses:copies.length,missing,unexpected,failures};
}
