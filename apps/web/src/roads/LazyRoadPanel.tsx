import type {ComponentProps} from 'react';
import {lazyPanel} from '../LazyPanel';
import {useOnceNeeded} from '../lazy-panel';
import {useSession} from '../Session';
import {readPrivateReference} from '../map/view-state';
import type {RoadPanel as Loaded} from './RoadPanel';
import {RoadShell} from './RoadShell';

const Selector=lazyPanel<ComponentProps<typeof Loaded>>(()=>import('./RoadPanel').then(m=>m.RoadPanel),'The road selector',()=><RoadShell/>);
/** Roads are private: the selector loads for a signed-in account, or to restore a section this tab had open. */
export function RoadPanel(props:ComponentProps<typeof Loaded>){
 const {session}=useSession();
 const needed=useOnceNeeded(()=>!!session?.authenticated||!!readPrivateReference('road'));
 return needed?<Selector {...props}/>:<RoadShell/>;
}
