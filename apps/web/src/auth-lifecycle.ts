export const mapsIdentity=import.meta.env.VITE_MAPS_AUTH_MODE!=='oidc-fixture';
export const sessionEndpoint=import.meta.env.BASE_URL+(mapsIdentity?'api/v1/maps-session/':'api/v1/auth/');
const intentKey='maps-signout:'+import.meta.env.BASE_URL;
let cookieName:Promise<string>|null=null;
async function intentCookie(){
 return await(cookieName??=crypto.subtle.digest('SHA-256',new TextEncoder().encode(import.meta.env.BASE_URL))
  .then(bytes=>'__Host-maps-signout-'+Array.from(new Uint8Array(bytes).slice(0,4),v=>v.toString(16).padStart(2,'0')).join('')));
}
/** The mark of a sign-out: it names the session that the person left, stays until the server has confirmed the end of that
 * session, and keeps Maps signed out meanwhile. Empty when there is none. */
export function localMark(){try{return mapsIdentity?localStorage.getItem(intentKey)??'':'';}catch{return '';}}
export async function signOutMark(){
 if(!mapsIdentity)return '';const local=localMark();if(local)return local;
 try{const name=await intentCookie()+'=';return document.cookie.split(';').map(v=>v.trim()).find(v=>v.startsWith(name))?.slice(name.length)??'';}catch{return '';}
}
// A tab that the browser had put away was not there to hear of a sign-out that is finished by now.
const lastKey='maps-signed-out:'+import.meta.env.BASE_URL;
let missed=(()=>{try{const last=localStorage.getItem(lastKey)??'',seen=sessionStorage.getItem(lastKey);sessionStorage.setItem(lastKey,last);return seen!==null&&seen!==last;}catch{return false;}})();
/** Whether somebody signed out that this tab may still keep work of. */
export async function signedOutMeanwhile(){const was=missed;missed=false;return was||!!await signOutMark();}
export function signOutFinished(){try{const now=crypto.randomUUID();localStorage.setItem(lastKey,now);sessionStorage.setItem(lastKey,now);}catch{/* without storage no work is kept either */}}
export async function persistSignOutMark(mark:string){
 if(!mapsIdentity)return;
 try{if(mark)localStorage.setItem(intentKey,mark);else localStorage.removeItem(intentKey);}catch{/* The cookie stands by itself. */}
 try{document.cookie=(await intentCookie())+'='+mark+'; Path=/; Secure; SameSite=Strict; Max-Age='+(mark?86400:0);}catch{/* The open page still knows it. */}
}
/** `marked`: the mark came or went. `finished`: another tab signed out, which can be over before this one sees the mark. */
export function listenSignOutMark(marked:()=>void,finished:()=>void){
 const update=(event:StorageEvent)=>{
  if(event.key===intentKey)marked();
  if(event.key===lastKey&&event.newValue){try{sessionStorage.setItem(lastKey,event.newValue);}catch{/* as above */}finished();}
 };window.addEventListener('storage',update);
 return()=>window.removeEventListener('storage',update);
}
