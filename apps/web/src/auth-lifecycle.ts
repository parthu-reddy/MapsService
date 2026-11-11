export const mapsIdentity=import.meta.env.VITE_MAPS_AUTH_MODE!=='oidc-fixture';
export const sessionEndpoint=import.meta.env.BASE_URL+(mapsIdentity?'api/v1/maps-session/':'api/v1/auth/');
const intentKey='maps-signout:'+import.meta.env.BASE_URL;
let cookieName:Promise<string>|null=null;
async function intentCookie(){
 return await(cookieName??=crypto.subtle.digest('SHA-256',new TextEncoder().encode(import.meta.env.BASE_URL))
  .then(bytes=>'__Host-maps-signout-'+Array.from(new Uint8Array(bytes).slice(0,4),v=>v.toString(16).padStart(2,'0')).join('')));
}
export function localIntent(){try{return mapsIdentity&&localStorage.getItem(intentKey)==='1';}catch{return false;}}
export async function hasSignOutIntent(){
 if(!mapsIdentity)return false;if(localIntent())return true;
 try{const name=await intentCookie();return document.cookie.split(';').some(v=>v.trim()===name+'=1');}catch{return false;}
}
export async function persistSignOutIntent(value:boolean){
 if(!mapsIdentity)return;
 try{if(value)localStorage.setItem(intentKey,'1');else localStorage.removeItem(intentKey);}catch{/* The denial-only cookie is an independent reload fallback. */}
 try{document.cookie=(await intentCookie())+'='+(value?'1':'')+'; Path=/; Secure; SameSite=Strict; Max-Age='+(value?86400:0);}catch{/* In-memory intent still closes this document. */}
}
export function listenSignOutIntent(listener:()=>void){
 const update=(event:StorageEvent)=>{if(event.key===intentKey)listener();};window.addEventListener('storage',update);
 return()=>window.removeEventListener('storage',update);
}
