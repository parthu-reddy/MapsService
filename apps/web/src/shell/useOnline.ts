import {useSyncExternalStore} from 'react';
const subscribe=(changed:()=>void)=>{window.addEventListener('online',changed);window.addEventListener('offline',changed);return ()=>{window.removeEventListener('online',changed);window.removeEventListener('offline',changed);};};
/** False only while the browser knows that it has no connection. */
export const useOnline=()=>useSyncExternalStore(subscribe,()=>navigator.onLine);
