import type {Page} from '@playwright/test';

// Read-only accounting around real platform calls. Weak references ensure the
// observer itself does not keep removed canvases/contexts alive. No worker,
// WebGL, request, event or cleanup behavior is suppressed.
export async function observeResources(page:Page){
 await page.addInitScript(()=>{
  const contexts:WeakRef<WebGLRenderingContext|WebGL2RenderingContext>[]=[],seen=new WeakSet<object>();let workers=0,next=0;
  const gpu:{context:WeakRef<WebGLRenderingContext|WebGL2RenderingContext>;kind:string;objects:{ref:WeakRef<object>;deleted:boolean}[]}[]=[];
  const keys=new Set<string>(),ids=new WeakMap<object,number>(),urls=new Set<string>();
  const originalWorker=window.Worker;
  window.Worker=new Proxy(originalWorker,{construct(target,args){const worker=Reflect.construct(target,args) as Worker;workers++;let terminated=false;const terminate=worker.terminate;worker.terminate=function(){if(!terminated){terminated=true;workers--;}return terminate.call(this);};return worker;}});
  const get=HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext=function(this:HTMLCanvasElement,...args:any[]){const context=(get as any).apply(this,args);if((args[0]==='webgl'||args[0]==='webgl2')&&context&&!seen.has(context)){
   seen.add(context);contexts.push(new WeakRef(context));
   for(const kind of ['Buffer','Texture','Program']){
    const objects:{ref:WeakRef<object>;deleted:boolean}[]=[],index=new WeakMap<object,{ref:WeakRef<object>;deleted:boolean}>();gpu.push({context:new WeakRef(context),kind,objects});
    const create=context['create'+kind],remove=context['delete'+kind];
    context['create'+kind]=function(...values:any[]){const object=create.apply(this,values);if(object){const row={ref:new WeakRef(object),deleted:false};objects.push(row);index.set(object,row);}return object;};
    context['delete'+kind]=function(object:object|null){if(object){const row=index.get(object);if(row)row.deleted=true;}return remove.call(this,object);};
   }
  }return context;} as typeof get;
  const add=document.addEventListener,remove=document.removeEventListener;
  const key=(listener:object,options:any)=>{let id=ids.get(listener);if(id===undefined){id=++next;ids.set(listener,id);}return id+':'+(typeof options==='boolean'?options:!!options?.capture);};
  document.addEventListener=function(this:Document,type:string,listener:any,options:any){if(type==='keydown'&&listener)keys.add(key(listener,options));return (add as any).call(this,type,listener,options);} as typeof add;
  document.removeEventListener=function(this:Document,type:string,listener:any,options:any){if(type==='keydown'&&listener)keys.delete(key(listener,options));return (remove as any).call(this,type,listener,options);} as typeof remove;
  const create=URL.createObjectURL,revoke=URL.revokeObjectURL;
  URL.createObjectURL=function(blob){const url=create.call(this,blob);urls.add(url);return url;};
  URL.revokeObjectURL=function(url){urls.delete(url);return revoke.call(this,url);};
  (window as any).__areaResourceRead=()=>({workers,keydown:keys.size,blobURLs:urls.size,webgl:contexts.filter(ref=>{const value=ref.deref();return value&&!value.isContextLost();}).length,canvases:document.querySelectorAll('canvas.maplibregl-canvas').length,gpu:Object.fromEntries(['Buffer','Texture','Program'].map(kind=>[kind,gpu.filter(row=>row.kind===kind&&row.context.deref()&&!row.context.deref()!.isContextLost()).reduce((n,row)=>n+row.objects.filter(o=>!o.deleted&&o.ref.deref()).length,0)]))});
 });
}
export async function resourceCounts(page:Page){return page.evaluate(()=>(window as any).__areaResourceRead()) as Promise<{workers:number;keydown:number;blobURLs:number;webgl:number;canvases:number;gpu:{Buffer:number;Texture:number;Program:number}}>;}
