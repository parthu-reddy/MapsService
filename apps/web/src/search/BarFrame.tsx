import type {KeyboardEvent,ReactNode} from 'react';
import {CircleUser,CornerUpRight,MapPin} from 'lucide-react';
import {AppSwitcher,IconButton,Surface} from '@labouffe/ui';
import {APPS} from '../quiet-sign-in';
import {LABEL} from '../shell/copy';

let tabbed=false;
if(typeof document!=='undefined'){document.addEventListener('keydown',event=>{tabbed=event.key==='Tab';},true);document.addEventListener('pointerdown',()=>{tabbed=false;},true);}
/** Passing through with Tab leaves the bar closed: open, it would take away the buttons that come next. */
export const passing=()=>tabbed;
export type Beside={directions:{disabled:boolean;open:()=>void};account?:{attention:boolean;open:()=>void;/** Room for the menu of the apps. A phone has it in the account panel. */apps:boolean}};
type Frame={open:boolean;covered:boolean;ground?:boolean;onKeyDownCapture?:(event:KeyboardEvent)=>void;children:ReactNode};
/** The floating bar itself, the same before and after its search code has arrived. */
export function BarFrame({open,covered,ground,onKeyDownCapture,children}:Frame){
 return <Surface as="nav" variant={open?'solid':'glass-float'} radius="xl" elevation={3} className="search-bar" data-open={open||undefined} data-ground={ground||undefined} data-covered={covered||undefined} aria-label={LABEL.searchAndAccount} onKeyDownCapture={onKeyDownCapture}>{children}</Surface>;
}
export const homeLink=<a className="brand-home" href={import.meta.env.BASE_URL} aria-label="labouffe Maps home"><MapPin size={22} aria-hidden="true"/></a>;
/** What stands beside the closed field. */
export function BarButtons({directions,account}:Beside){
 return <><IconButton surface="none" label={LABEL.directions} disabled={directions.disabled} onClick={directions.open}><CornerUpRight size={22}/></IconButton>
  {account&&<IconButton surface="none" label={account.attention?LABEL.accountNeedsAttention:LABEL.account} data-attention={account.attention||undefined} onClick={account.open}><CircleUser size={22}/></IconButton>}
  {account?.apps&&<AppSwitcher surface="none" current="maps" addresses={APPS}/>}</>;
}
