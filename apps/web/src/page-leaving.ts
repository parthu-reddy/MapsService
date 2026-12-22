// Whether this page has started to leave: a reload, a link or a closed tab. Firefox and WebKit cut its requests within
// milliseconds of beforeunload, while the page still runs, so a request that fails now says nothing about access.
// The page may stay after all (a download, a stopped load): being shown again or used by a person ends the state.
let leaving=false;
export const pageLeaving=()=>leaving;
export function watchPageLeaving(){
 const leave=()=>{leaving=true;},stay=()=>{leaving=false;},used=(event:Event)=>{if(event.isTrusted)leaving=false;};
 const listeners=[['beforeunload',leave],['pagehide',leave],['pageshow',stay],['pointerdown',used],['keydown',used]] as const;
 leaving=false;
 for(const [type,listener] of listeners)window.addEventListener(type,listener as (event:Event)=>void);
 return ()=>{for(const [type,listener] of listeners)window.removeEventListener(type,listener as (event:Event)=>void);};
}
