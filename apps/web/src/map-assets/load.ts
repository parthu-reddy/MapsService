import {anySignal} from '../signals';
/** Every file a map asset release must list, and nothing else: internal/mapassets RequiredAssets() (21 fixed files and
 * one PBF per pinned glyph range). TestBrowserRequiredAssetsMatch keeps the two lists equal. */
export const REQUIRED_ASSETS: readonly string[] = [
  "styles/streets.json",
  "styles/dark.json",
  "fonts/NotoSans-Regular.ttf",
  "fonts/NotoSansDevanagari-Regular.ttf",
  "fonts/NotoSansKannada-Regular.ttf",
  "fonts/NotoSansTamil-Regular.ttf",
  "fonts/NotoSansTelugu-Regular.ttf",
  "fonts/NotoSansMalayalam-Regular.ttf",
  "fonts/NotoSansBengali-Regular.ttf",
  "fonts/NotoSansGujarati-Regular.ttf",
  "fonts/NotoSansGurmukhi-Regular.ttf",
  "fonts/NotoSansOriya-Regular.ttf",
  "fonts/OFL.txt",
  "fonts/font-lock.json",
  "sprites/poi.png",
  "sprites/poi.json",
  "sprites/poi@2x.png",
  "sprites/poi@2x.json",
  "schema.json",
  "capabilities.json",
  "ATTRIBUTION.txt",
  "glyphs/0-255.pbf",
  "glyphs/256-511.pbf",
  "glyphs/512-767.pbf",
  "glyphs/768-1023.pbf",
  "glyphs/1024-1279.pbf",
  "glyphs/1280-1535.pbf",
  "glyphs/2304-2559.pbf",
  "glyphs/2560-2815.pbf",
  "glyphs/2816-3071.pbf",
  "glyphs/3072-3327.pbf",
  "glyphs/3328-3583.pbf",
  "glyphs/6656-6911.pbf",
  "glyphs/7168-7423.pbf",
  "glyphs/7424-7679.pbf",
  "glyphs/7680-7935.pbf",
  "glyphs/7936-8191.pbf",
  "glyphs/8192-8447.pbf",
  "glyphs/8448-8703.pbf",
  "glyphs/8704-8959.pbf",
  "glyphs/9472-9727.pbf",
  "glyphs/9728-9983.pbf",
  "glyphs/11264-11519.pbf",
  "glyphs/11520-11775.pbf",
  "glyphs/11776-12031.pbf",
  "glyphs/42496-42751.pbf",
  "glyphs/42752-43007.pbf",
  "glyphs/43008-43263.pbf",
  "glyphs/43264-43519.pbf",
  "glyphs/43776-44031.pbf",
  "glyphs/64256-64511.pbf",
  "glyphs/65024-65279.pbf",
  "glyphs/65280-65535.pbf",
];
export type AssetRelease = {version: number; revision: string; asset_url: string; tilejson: string; files: Record<string,{sha256:string;content_type:string}>};
async function bounded(response: Response): Promise<ArrayBuffer> {
  if (!response.body) throw Error('Map asset response has no body.');
  const reader=response.body.getReader(),chunks:Uint8Array[]=[];let length=0;
  try {
    for (;;) {const {value,done}=await reader.read();if(done)break;length+=value.length;if(length>1048576)throw Error('Map asset exceeds the bounded release limit.');chunks.push(value);}
  } finally {await reader.cancel();reader.releaseLock();}
  const bytes=new Uint8Array(length);let offset=0;for(const chunk of chunks){bytes.set(chunk,offset);offset+=chunk.length;}return bytes.buffer;
}
type Read=(url:string, signal:AbortSignal)=>Promise<Response>;
const digest=/^[a-f0-9]{64}$/;
/** Accept a release.json only for the URL it is published at, and only when it names exactly the required files: no
 * unknown or traversing path, and none missing. */
export function checkRelease(value: unknown, releaseURL: string): AssetRelease {
  const release=value as AssetRelease,invalid=()=>Error('Invalid map asset release.');
  if (typeof release!=='object' || release===null || release.version!==1 || typeof release.revision!=='string' || !digest.test(release.revision) || typeof release.asset_url!=='string' || typeof release.tilejson!=='string' || typeof release.files!=='object' || release.files===null) throw invalid();
  if (releaseURL!==release.asset_url+'/release.json' || !releaseURL.endsWith('/assets/'+release.revision+'/release.json')) throw invalid();
  const names=Object.keys(release.files);
  if (names.length!==REQUIRED_ASSETS.length || REQUIRED_ASSETS.some(name=>!Object.hasOwn(release.files,name)) || names.some(name=>!digest.test(release.files[name]?.sha256) || typeof release.files[name].content_type!=='string')) throw invalid();
  return release;
}
/** Read release.json itself, for a deployment whose startup document does not carry it. */
export async function readRelease(releaseURL: string, signal: AbortSignal, read?: Read): Promise<AssetRelease> {
  const deadline=anySignal([signal,AbortSignal.timeout(20000)]);
  const index=await (read?read(releaseURL,deadline):fetch(releaseURL,{signal:deadline,credentials:'omit',redirect:'error'}));
  if (!index.ok) throw Error('Map asset index unavailable. Restore local resources and retry.');
  return checkRelease(JSON.parse(new TextDecoder().decode(await bounded(index))),releaseURL);
}
type Request={url:string;type?:string};
/** One line per client startup stage (docs/development/TELEMETRY.md). `error_kind` is null when the stage succeeded. */
export function stageLine(stage: 'startup'|'style_verify'|'asset_verify'|'map_load'|'map_tiles', runID: string, started: number, errorKind: string|null, detail: Record<string,unknown>={}):void {
  console.info(JSON.stringify({operation:'startup',stage,run_id:runID,elapsed_ms:Math.max(0,Math.round(performance.now()-started)),error_kind:errorKind,...detail}));
}
const opened=new Map<string,VerifiedAssets>();
/** Serves one release's files to MapLibre through the `verified` protocol. MapLibre asks for a file when it needs it;
 * the bytes are hashed here and handed over only when they match release.json. */
export class VerifiedAssets {
  readonly #id=crypto.randomUUID();
  readonly #created=performance.now();
  #files=0;
  #settled=false;
  readonly #prefix:string;
  readonly #release:AssetRelease;
  readonly #failed:(error:Error)=>void;
  readonly #read:Read|undefined;
  /** `failed` hears of every refused file. MapLibre itself only warns about a font it could not load. */
  constructor(release: AssetRelease, failed: (error:Error)=>void, read?: Read) {
    this.#release=release;this.#prefix=release.asset_url+'/';this.#failed=failed;this.#read=read;opened.set(this.#id,this);
  }
  close():void { opened.delete(this.#id); }
  /** The map's load event, or why it will not come. Only the first call counts. */
  mapLoad(errorKind: string|null):void {
    if (this.#settled) return;
    this.#settled=true;
    // Files are checked as MapLibre asks for them, so the asset stage is over when the map has loaded.
    if (errorKind===null) stageLine('asset_verify',this.#id,this.#created,null,{files:this.#files});
    stageLine('map_load',this.#id,this.#created,errorKind);
  }
  /** Tiles in view were asked for again in vain, or none is missing any more. */
  tilesMissing(missing: boolean):void { stageLine('map_tiles',this.#id,this.#created,missing?'tiles_missing':null); }
  owns(url: string):boolean { return url.startsWith(this.#prefix); }
  /** The address MapLibre must request instead of an asset's own URL. */
  url(raw: string):string {
    if (!this.owns(raw)) throw Error('Unapproved public map resource.');
    return 'verified://'+this.#id+'/'+raw.slice(this.#prefix.length);
  }
  async bytes(path: string, signal: AbortSignal): Promise<ArrayBuffer> {
    // The style's glyph URL names the font stack; the release lists each range once.
    const name=path.replace(/^glyphs\/[^/]+\/(?=\d+-\d+\.pbf$)/,'glyphs/'),started=performance.now();
    let stage='asset_name';
    try {
      const expected=Object.hasOwn(this.#release.files,name)?this.#release.files[name]:undefined;
      if (!expected) throw Error('Map asset is not in this release.');
      // An asset URL is immutable, so a mismatch is a damaged cached copy or a wrong server. Past the cache once, then refuse.
      for (const cache of ['default','reload'] as const) {
        stage='resource_transport';
        const deadline=anySignal([signal,AbortSignal.timeout(20000)]),url=this.#prefix+name;
        const response=await (this.#read?this.#read(url,deadline):fetch(url,{signal:deadline,credentials:'omit',cache,redirect:'error'}));
        if (!response.ok) throw Error('Map asset unavailable: '+name+'. Restore local resources and retry.');
        stage='bounded_body';
        const body=await bounded(response);
        stage='integrity';
        const hash=[...new Uint8Array(await crypto.subtle.digest('SHA-256',body))].map(b=>b.toString(16).padStart(2,'0')).join('');
        signal.throwIfAborted();
        if (hash===expected.sha256 && response.headers.get('content-type')===expected.content_type) {
          if (name.startsWith('styles/')) stageLine('style_verify',this.#id,started,null);
          else this.#files++;
          return body;
        }
        this.#diagnostic(name,stage,cache==='default'?'mismatch_retried':'mismatch_refused',started);
      }
      throw Error('Map asset integrity failed: '+name+'. Restore the verified release and retry.');
    } catch (error) {
      if (signal.aborted) throw error;
      if (stage!=='integrity') this.#diagnostic(name,stage,'resource_rejected',started);
      this.#failed(error instanceof Error?error:Error('Map asset unavailable.'));
      throw error;
    }
  }
  /** A refused or retried file. The line never names it: only whether it was a style, and the step that failed. */
  #diagnostic(name: string, step: string, errorKind: string, started: number):void {
    stageLine(name.startsWith('styles/')?'style_verify':'asset_verify',this.#id,started,errorKind,{step});
  }
}
/** The handler to register once with MapLibre's addProtocol('verified', …); each map's own VerifiedAssets answers it. */
export async function loadVerified(request: Request, controller: AbortController): Promise<{data:any}> {
  const [,id,path]=/^verified:\/\/([a-f0-9-]{36})\/(.+)$/.exec(request.url)??[];
  const assets=id===undefined?undefined:opened.get(id);
  if (!assets) throw Error('Unapproved public map resource.');
  const body=await assets.bytes(path,controller.signal);
  return {data:request.type==='json'?JSON.parse(new TextDecoder().decode(body)):body};
}
