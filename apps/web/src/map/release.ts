/** Public release pinning only. A renderer must be recreated on explicit reload.
 * This module never authenticates, grants private access or falls back to a new set. */
export type Service = 'graph' | 'tiles' | 'search' | 'postal';
type Services = Record<Exclude<Service,'postal'>,string> & Partial<Record<'postal',string>>;
export type ReleasePin = Readonly<{contract: 1|2; release: string; expires_at_utc: string;
  synthetic: boolean; services: Readonly<Services>; source_times?: Readonly<Partial<Record<"tiles"|"search",string>>>}>;
export class ReleaseError extends Error {
  readonly code: string;
  constructor(code: string) { super(code); this.code = code; }
}
export class ReleaseClient {
  #pin: ReleasePin | undefined;
  readonly #base: URL;
  readonly #contract:1|2;
  onFailure?: (code:string)=>void;
  onRecovery?: ()=>void;
  readonly #failedServices=new Set<Service>();
  #diagnostic(code:string, stage:string, response:Response|undefined, started:number):void {
    console.info(JSON.stringify({operation:'public_release',stage,cause:code,elapsed_ms:Math.max(0,Math.round(performance.now()-started)),request_id:response?.headers.get('X-Request-ID')?.match(/^[a-zA-Z0-9-]{1,80}$/)?.[0]??null}));
  }
  #failure(code:string, stage:string, response?:Response, started=performance.now()): never {
    this.onFailure?.(code);
    this.#diagnostic(code,stage,response,started);
    throw new ReleaseError(code);
  }
  constructor(base: string, contract:1|2=1) {
    if(contract!==1&&contract!==2)throw new ReleaseError('INVALID_RELEASE_BASE');
    this.#contract=contract;
    this.#base = new URL(base);
    if (!['http:', 'https:'].includes(this.#base.protocol) || this.#base.username || this.#base.password ||
        this.#base.search || this.#base.hash || !this.#base.pathname.endsWith('/')) throw new ReleaseError('INVALID_RELEASE_BASE');
  }
  get pin(): ReleasePin | undefined { return this.#pin; }
  async #send(url:string|URL, init:RequestInit, stage:string):Promise<Response>{
    const started=performance.now(),caller=init.signal;
    try{return await fetch(url,{...init,signal:AbortSignal.any([...(caller?[caller]:[]),AbortSignal.timeout(20000)])});}
    catch{
      if(caller?.aborted){console.info(JSON.stringify({operation:'public_release',stage,cause:'request_cancelled',elapsed_ms:Math.round(performance.now()-started),request_id:null}));throw new DOMException('Request cancelled','AbortError');}
      return this.#failure('RELEASE_UNAVAILABLE',stage,undefined,started);
    }
  }
  async connect(signal?: AbortSignal): Promise<ReleasePin> {
    if (this.#pin) return this.#pin;
    const started=performance.now();
    const response = await this.#send(new URL(`v${this.#contract}/context`, this.#base), {credentials: 'omit', cache: 'no-store', redirect: 'error', referrerPolicy:'no-referrer', signal},'context_transport');
    if (response.status === 409 || response.status === 426) this.#failure('RELEASE_RELOAD_REQUIRED','context_response',response,started);
    if (!response.ok) this.#failure('RELEASE_UNAVAILABLE','context_response',response,started);
    let p;
    try { p = await publicJSON(response,65536); }
    catch(error) {
      this.#diagnostic('INVALID_RELEASE_CONTEXT','context_decode',response,started);
      throw error;
    }
    signal?.throwIfAborted();
    try {
      if (!p || p.contract !== this.#contract || typeof p.release !== 'string' || typeof p.expires_at_utc !== 'string' || !/^[a-f0-9]{64}$/.test(p.release) || typeof p.synthetic !== 'boolean' ||
          !Number.isFinite(Date.parse(p.expires_at_utc)) || Date.parse(p.expires_at_utc) <= Date.now()) throw new ReleaseError('INVALID_RELEASE_CONTEXT');
      const services = {} as Services;
      for (const service of ['graph', 'tiles', 'search'] as const) {
        const expected = new URL(`v${this.#contract}/sets/${p.release}/${service}/`, this.#base);
        if (typeof p.services?.[service] !== 'string' || new URL(p.services[service], this.#base).href !== expected.href) throw new ReleaseError('RELEASE_CONTEXT_MISMATCH');
        services[service] = expected.href;
      }
      if(p.services?.postal!==undefined){
        const expected=new URL(`v${this.#contract}/sets/${p.release}/postal/`,this.#base);
        if(typeof p.services.postal!=='string'||new URL(p.services.postal,this.#base).href!==expected.href)throw new ReleaseError('RELEASE_CONTEXT_MISMATCH');
        services.postal=expected.href;
      }
      const sourceTimes:Partial<Record<'tiles'|'search',string>>={};
      if(p.source_times!==undefined){
        if(!p.source_times||typeof p.source_times!=='object'||Array.isArray(p.source_times))throw new ReleaseError('INVALID_RELEASE_CONTEXT');
        for(const key of ['tiles','search'] as const){
          const value=p.source_times[key];
          if(value===undefined)continue;
          if(typeof value!=='string'||value.length>40||!Number.isFinite(Date.parse(value)))throw new ReleaseError('INVALID_RELEASE_CONTEXT');
          sourceTimes[key]=value;
        }
      }
      // Concurrent connects may finish out of order across a switch. First pin wins
      // for this client; no later response can replace a renderer's chosen set.
      this.#pin ??= Object.freeze({contract: this.#contract, release: p.release, expires_at_utc: p.expires_at_utc,
        synthetic: p.synthetic, services: Object.freeze(services),...(p.source_times===undefined?{}:{source_times:Object.freeze(sourceTimes)})});
      return this.#pin;
    } catch(error) {
      this.#diagnostic(error instanceof ReleaseError ? error.code : 'INVALID_RELEASE_CONTEXT','context_identity',response,started);
      throw error;
    }
  }
  url(service: Service, path: string): string {
    const pin = this.#pin;
    if (!pin || Date.now() >= Date.parse(pin.expires_at_utc)) this.#failure('RELEASE_RELOAD_REQUIRED','pin');
    if (!path || path.startsWith('/') || /[\\#]/.test(path) || /%/.test(path.split('?')[0]) || path.split('?')[0].split('/').some(p => p === '..' || p === '.')) throw new ReleaseError('INVALID_RELEASE_PATH');
    const base=pin.services[service];
    if(!base)throw new ReleaseError('RELEASE_CAPABILITY_UNAVAILABLE');
    const url = new URL(path, base);
    if (!url.href.startsWith(base)) throw new ReleaseError('RELEASE_CONTEXT_MISMATCH');
    return url.href;
  }
  async fetch(service: Service, path: string, signal?: AbortSignal, body?: unknown): Promise<Response> {
    const pin = this.#pin;
    const started=performance.now();
    try {
    const response = await this.#send(this.url(service, path), {credentials: 'omit', redirect: 'error', cache: 'no-store', referrerPolicy: 'no-referrer', signal, method: body === undefined ? 'GET' : 'POST', headers: {Accept: 'application/json', ...(body === undefined ? {} : {'Content-Type': 'application/json'})}, ...(body === undefined ? {} : {body: JSON.stringify(body)})},'service_transport');
    if (response.status === 409 || response.status === 426) this.#failure('RELEASE_RELOAD_REQUIRED','response',response,started);
    if (response.status >= 500 || response.status === 429) this.#failure('RELEASE_UNAVAILABLE','response',response,started);
    if (response.headers.get('X-Maps-Release') !== pin?.release || response.headers.get('X-Maps-Contract') !== String(this.#contract)) this.#failure('RELEASE_CONTEXT_MISMATCH','response',response,started);
    if(response.ok&&this.#failedServices.delete(service)&&this.#failedServices.size===0)this.onRecovery?.();
    return response;
    }catch(error){if(!signal?.aborted)this.#failedServices.add(service);throw error;}
  }
  async request(service: Service, path: string, signal?: AbortSignal): Promise<Response> {
    const response = await this.fetch(service, path, signal);
    if (!response.ok) throw new ReleaseError('RELEASE_UNAVAILABLE');
    return response;
  }
  resource(raw: string): string {
    const url = new URL(raw, this.url('tiles', 'map.json'));
    if (url.username || url.password || url.search || url.hash || !url.href.startsWith(this.#pin!.services.tiles)) throw new ReleaseError('RELEASE_CONTEXT_MISMATCH');
    // Renderer placeholders are retained; decoding must not create path traversal.
    if (url.pathname.split('/').some(p => ['.', '..'].includes(decodeURIComponent(p)))) throw new ReleaseError('INVALID_RELEASE_PATH');
    return url.href;
  }
}


export async function publicJSON(response:Response, limit=65536):Promise<any>{
 const reader=response.body?.getReader();if(!reader)throw new ReleaseError('INVALID_RELEASE_CONTEXT');
 const chunks:Uint8Array[]=[];let size=0;
 try{for(;;){const {done,value}=await reader.read();if(done)break;size+=value.length;if(size>limit)throw new ReleaseError('INVALID_RELEASE_CONTEXT');chunks.push(value);}}
 finally{await reader.cancel();reader.releaseLock();}
 const bytes=new Uint8Array(size);let offset=0;for(const b of chunks){bytes.set(b,offset);offset+=b.length;}
 try{return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));}catch{throw new ReleaseError('INVALID_RELEASE_CONTEXT');}
}

/** Discover only this deployment's public host; never trust a redirect or URL
 * from an arbitrary bootstrap response. Missing configuration keeps the existing
 * unavailable-release screen. The same browser build works at either base. */
export async function publicStartup(base:string,signal:AbortSignal):Promise<string|null>{
 const expected=base+'api/v1/release/';
 const started=performance.now();let stage='startup_discovery_transport';
 const fail=(cause:string,response?:Response):null=>{console.info(JSON.stringify({operation:'public_release',stage,cause,elapsed_ms:Math.max(0,Math.round(performance.now()-started)),request_id:response?.headers.get('X-Request-ID')?.match(/^[a-zA-Z0-9-]{1,80}$/)?.[0]??null}));return null;};
 try{
  const response=await fetch(expected+'bootstrap',{signal:AbortSignal.any([signal,AbortSignal.timeout(5000)]),credentials:'omit',redirect:'error',cache:'no-store',referrerPolicy:'no-referrer'});
  if(!response.ok)return response.status===404?null:fail('discovery_unavailable',response);
  stage='startup_discovery_decode';
  if(!response.headers.get('content-type')?.startsWith('application/json'))return fail('discovery_invalid',response);
  const value:unknown=await publicJSON(response,1024);
  signal.throwIfAborted();
  if(typeof value!=='object'||value===null)return fail('discovery_invalid',response);
  const v=value as Record<string,unknown>;
  return v.version===1&&v.base===expected?expected:fail('discovery_invalid',response);
 }catch{return fail(signal.aborted?'request_cancelled':stage==='startup_discovery_decode'?'discovery_invalid':'discovery_unavailable');}
}
