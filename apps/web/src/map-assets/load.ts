/** Every file a map asset release must list, and nothing else: internal/mapassets RequiredAssets() (14 fixed files and
 * one PBF per pinned glyph range). TestBrowserRequiredAssetsMatch keeps the two lists equal. */
export const REQUIRED_ASSETS: readonly string[] = [
  "styles/streets.json",
  "styles/dark.json",
  "fonts/NotoSans-Regular.ttf",
  "fonts/NotoSansDevanagari-Regular.ttf",
  "fonts/NotoSansKannada-Regular.ttf",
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
  "glyphs/3072-3327.pbf",
  "glyphs/6656-6911.pbf",
  "glyphs/7168-7423.pbf",
  "glyphs/7424-7679.pbf",
  "glyphs/7680-7935.pbf",
  "glyphs/7936-8191.pbf",
  "glyphs/8192-8447.pbf",
  "glyphs/8448-8703.pbf",
  "glyphs/8704-8959.pbf",
  "glyphs/9472-9727.pbf",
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
/** Verify declared local assets before rendering; renderer fallback must not hide a failed release. */
export async function verifyAssets(releaseURL: string, signal: AbortSignal, read?: (url:string, signal:AbortSignal)=>Promise<Response>): Promise<AssetRelease> {
  const started=performance.now(),runID=crypto.randomUUID();
  const diagnostic=(stage:string,cause:string)=>console.info(JSON.stringify({operation:'map_asset_verification',stage,run_id:runID,elapsed_ms:Math.max(0,Math.round(performance.now()-started)),cause}));
  const deadline=AbortSignal.any([signal,AbortSignal.timeout(20000)]);
  const index = await (read?read(releaseURL,deadline):fetch(releaseURL,{signal:deadline,credentials:'omit',cache:'reload',redirect:'error'}));
  if (!index.ok) throw Error('Map asset index unavailable. Restore local resources and retry.');
  const release = JSON.parse(new TextDecoder().decode(await bounded(index))) as AssetRelease;
  const base = new URL(release.asset_url);
  if (release.version !== 1 || base.origin !== new URL(releaseURL).origin || !/^[a-f0-9]{64}$/.test(release.revision) || !releaseURL.endsWith('/assets/'+release.revision+'/release.json') ) throw Error('Invalid map asset release.');
  // The index must name exactly the required files: no fetch of an unknown or traversing path, and none missing.
  const names=Object.keys(release.files);
  if (names.length!==REQUIRED_ASSETS.length || REQUIRED_ASSETS.some(name=>!Object.hasOwn(release.files,name))) {diagnostic('index_names','unexpected_file_set');throw Error('Invalid map asset release.');}
  const entries=Object.entries(release.files);
  // Two workers retain the per-response 1 MiB bound while avoiding one serial network RTT per file.
  const failure=new AbortController(),resourceSignal=AbortSignal.any([deadline,failure.signal]);
  let next=0,firstFailure:unknown;
  const worker=async()=>{
   let stage='resource_transport';
   try {for(;;){
    if(resourceSignal.aborted)throw resourceSignal.reason;
    const index=next++;if(index>=entries.length)return;
    const [name,expected]=entries[index];
    stage='resource_transport';
    const response = await (read?read(base.href+'/'+name,resourceSignal):fetch(base.href+'/'+name,{signal:resourceSignal,credentials:'omit',cache:'reload',redirect:'error'}));
    if (!response.ok) throw Error('Map asset unavailable: '+name+'. Restore local resources and retry.');
    stage='bounded_body';
    const body = await bounded(response);
    stage='integrity';
    const digest = [...new Uint8Array(await crypto.subtle.digest('SHA-256',body))].map(b=>b.toString(16).padStart(2,'0')).join('');
    if (digest!==expected.sha256 || response.headers.get('content-type')!==expected.content_type) throw Error('Map asset integrity failed: '+name+'. Restore the verified release and retry.');
   }}catch(error){if(firstFailure===undefined){firstFailure=error;diagnostic(stage,deadline.aborted?'cancelled_or_deadline':'resource_rejected');}failure.abort();}
  };
  // Always settle the peer before returning; a failed release must leave no
  // background fetch/hash work or partly verified release visible to callers.
  await Promise.all([worker(),worker()]);
  if(firstFailure!==undefined)throw firstFailure;
  if(resourceSignal.aborted)throw resourceSignal.reason;
  return release;
}
