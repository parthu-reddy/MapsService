/** Verify declared local assets before rendering; renderer fallback must not hide a failed release. */
export type AssetRelease = {version: number; revision: string; asset_url: string; tilejson: string; files: Record<string,{sha256:string;content_type:string}>};
async function bounded(response: Response): Promise<ArrayBuffer> {
  if (!response.body) throw Error('Map asset response has no body.');
  const reader=response.body.getReader(),chunks:Uint8Array[]=[];let length=0;
  try {
    for (;;) {const {value,done}=await reader.read();if(done)break;length+=value.length;if(length>1048576)throw Error('Map asset exceeds the bounded release limit.');chunks.push(value);}
  } finally {await reader.cancel();reader.releaseLock();}
  const bytes=new Uint8Array(length);let offset=0;for(const chunk of chunks){bytes.set(chunk,offset);offset+=chunk.length;}return bytes.buffer;
}
export async function verifyAssets(releaseURL: string, signal: AbortSignal, read?: (url:string, signal:AbortSignal)=>Promise<Response>): Promise<AssetRelease> {
  const deadline=AbortSignal.any([signal,AbortSignal.timeout(20000)]);
  const index = await (read?read(releaseURL,deadline):fetch(releaseURL,{signal:deadline,credentials:'omit',cache:'reload',redirect:'error'}));
  if (!index.ok) throw Error('Map asset index unavailable. Restore local resources and retry.');
  const release = JSON.parse(new TextDecoder().decode(await bounded(index))) as AssetRelease;
  const base = new URL(release.asset_url);
  if (release.version !== 1 || base.origin !== new URL(releaseURL).origin || !/^[a-f0-9]{64}$/.test(release.revision) || !releaseURL.endsWith('/assets/'+release.revision+'/release.json') || Object.keys(release.files).length !== 17) throw Error('Invalid map asset release.');
  // Serial reads bound transient memory and stop at the first diagnosed failure.
  for (const [name, expected] of Object.entries(release.files)) {
    if (!/^[A-Za-z0-9_@.\/-]+$/.test(name) || name.split('/').some(p => p==='..'||p==='')) throw Error('Invalid map asset path.');
    const response = await (read?read(base.href+'/'+name,deadline):fetch(base.href+'/'+name,{signal:deadline,credentials:'omit',cache:'reload',redirect:'error'}));
    if (!response.ok) throw Error('Map asset unavailable: '+name+'. Restore local resources and retry.');
    const body = await bounded(response);
    const digest = [...new Uint8Array(await crypto.subtle.digest('SHA-256',body))].map(b=>b.toString(16).padStart(2,'0')).join('');
    if (digest!==expected.sha256 || response.headers.get('content-type')!==expected.content_type) throw Error('Map asset integrity failed: '+name+'. Restore the verified release and retry.');
  }
  return release;
}
