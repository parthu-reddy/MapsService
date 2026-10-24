// Own asynchronous resources for the lifetime of one mounted studio. Closing
// the dialog releases work/URLs while intentionally retaining the bounded draft.
export class StudioResources {
 #request:{controller:AbortController;timer:ReturnType<typeof setTimeout>}|null=null;
 #urls=new Map<string,ReturnType<typeof setTimeout>>();
 request(){
  this.cancelRequest();const controller=new AbortController();
  const work={controller,timer:setTimeout(()=>this.cancelRequest(),5000)};this.#request=work;
  return {signal:controller.signal,finish:()=>{clearTimeout(work.timer);if(this.#request===work)this.#request=null;}};
 }
 cancelRequest(){const work=this.#request;this.#request=null;if(work){clearTimeout(work.timer);work.controller.abort();}}
 objectURL(blob:Blob){const url=URL.createObjectURL(blob);this.#urls.set(url,setTimeout(()=>this.releaseURL(url),1000));return url;}
 releaseURL(url:string){const timer=this.#urls.get(url);if(timer!==undefined){clearTimeout(timer);this.#urls.delete(url);URL.revokeObjectURL(url);}}
 dispose(){this.cancelRequest();for(const url of this.#urls.keys())this.releaseURL(url);}
}
export const RETAINED_BYTES=8*1024*1024;
export type RepairRecord={before:string|null;after:string;reason?:string};
export function repairHistory(previous:RepairRecord[],next:RepairRecord):RepairRecord[]{
 const values=[...previous,next].slice(-100);let bytes=2;const retained:RepairRecord[]=[];
 for(let i=values.length-1;i>=0;i--){const size=new TextEncoder().encode(JSON.stringify(values[i])).byteLength+(retained.length?1:0);if(bytes+size>RETAINED_BYTES)break;bytes+=size;retained.unshift(values[i]);}
 return retained;
}
