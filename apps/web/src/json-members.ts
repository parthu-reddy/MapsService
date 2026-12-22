// Byte-exact reading of a JSON object's members. Public code (saved routes) and the metadata editor both use it, so it
// sits outside metadata/, which loads only when a signed-in user opens it.
export const BYTES=65536;
export function fit(text:string,limit=BYTES){return new TextEncoder().encode(text).byteLength<=limit;}
// Extract raw top-level values. JSON.parse checks grammar only; accepted decimal
// tokens are never rebuilt from JavaScript Number. Keys stay in a Map so names
// such as __proto__ remain ordinary data. Server validation is authoritative.
export function members(raw:string):Map<string,string>{
 if(!fit(raw))throw Error('PAYLOAD_TOO_LARGE');const parsed=JSON.parse(raw);if(!parsed||Array.isArray(parsed)||typeof parsed!=='object')throw Error('Expected a JSON object.');
 let i=0;const skip=()=>{while(/\s/.test(raw[i]??'!'))i++;};const stringEnd=()=>{i++;while(i<raw.length){if(raw[i]==='\\'){i+=2;continue;}if(raw[i++]==='"')return;}throw Error('Invalid JSON string.');};
 const result=new Map<string,string>();skip();i++;skip();while(raw[i]!=='}'){
  const start=i;stringEnd();const key=JSON.parse(raw.slice(start,i)) as string;if(result.has(key))throw Error('DUPLICATE_KEY');skip();i++;skip();const from=i;let depth=0;
  while(i<raw.length){const ch=raw[i];if(ch==='"'){stringEnd();continue;}if(ch==='['||ch==='{')depth++;if(ch===']'||ch==='}'){if(depth===0)break;depth--;}if(ch===','&&depth===0)break;i++;}
  result.set(key,raw.slice(from,i).trim());skip();if(raw[i]===','){i++;skip();}else break;
 };return result;
}
export function object(fields:Map<string,string>){return '{'+[...fields].map(([k,v])=>JSON.stringify(k)+':'+v).join(',')+'}';}
