/** Which tools Studio has, for whom, and how the keyboard walks its rail. The page knows no roles, so any signed-in
 * account gets the tools and the server stays the judge of every write. */
export type ToolID='areas'|'roads'|'compare'|'analyses';
export type Tool={id:ToolID;label:string};
const TOOLS:readonly Tool[]=[{id:'areas',label:'Areas'},{id:'roads',label:'Road notes'},{id:'compare',label:'Compare'},{id:'analyses',label:'Analyses'}];

/** `release` is a pinned map release, such as the national site's: it serves no routing analyses. */
export function studioTools({signedIn,release}:{signedIn:boolean;release:boolean}):readonly Tool[]{
 return signedIn?TOOLS.filter(tool=>tool.id!=='analyses'||!release):[];
}
/** `session` is null while unknown: before the first answer, and after a check that failed. Only a definite answer
 * signs a Studio user out, so that a lost connection does not take an open drawing off the screen. */
export function studioAccess(session:{authenticated:boolean}|null,wasSignedIn:boolean):'in'|'out'|'checking'{
 if(session)return session.authenticated?'in':'out';
 return wasSignedIn?'in':'checking';
}
/** The rail button an arrow, Home or End key moves to, or null for any other key. */
export function railStep(key:string,at:number,count:number,vertical:boolean):number|null{
 if(key==='Home')return 0;
 if(key==='End')return count-1;
 const step=key===(vertical?'ArrowDown':'ArrowRight')?1:key===(vertical?'ArrowUp':'ArrowLeft')?-1:0;
 return step?(at+step+count)%count:null;
}
