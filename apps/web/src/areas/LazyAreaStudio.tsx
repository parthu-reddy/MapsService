import {useRef,useState,type ComponentProps} from 'react';
import {lazyPanel} from '../LazyPanel';
import {useOnceNeeded} from '../lazy-panel';
import {useSession} from '../Session';
import {readPrivateReference} from '../map/view-state';
import type {AreaStudio as Loaded} from './AreaStudio';

type Props=ComponentProps<typeof Loaded>;
const Studio=lazyPanel<Props>(()=>import('./AreaStudio').then(m=>m.AreaStudio),'Area studio');
/** The button and overlay status are always here. The studio, its editor and terra-draw load for a signed-in account,
 * to restore a saved area this tab was showing, or when the button is used. */
export function AreaStudio(props:Pick<Props,'releaseURL'|'workspaceMap'|'shown'>){
 const {session}=useSession();
 const [open,setOpen]=useState(false),[status,setStatus]=useState('No saved area selected.');
 const opener=useRef<HTMLButtonElement>(null);
 const needed=useOnceNeeded(()=>open||!!session?.authenticated||!!readPrivateReference('area'));
 return <><button ref={opener} onClick={()=>setOpen(true)}>Open area studio</button><p role="status" aria-label="Area overlay status">{status}</p>{needed&&<Studio {...props} open={open} setOpen={setOpen} opener={opener} onOverlayStatus={setStatus}/>}</>;
}
