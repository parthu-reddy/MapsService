import {useSyncExternalStore} from 'react';

const watch=(changed:()=>void)=>{document.addEventListener('visibilitychange',changed);return()=>document.removeEventListener('visibilitychange',changed);};
/** Whether the tab is in front. A hidden one asks nothing. */
export const usePageSeen=()=>useSyncExternalStore(watch,()=>document.visibilityState==='visible',()=>true);
export const viewerZone=()=>Intl.DateTimeFormat().resolvedOptions().timeZone;
