import type {ReactNode} from 'react';
import type {Level} from './navigation';

/** One level of the sheet. It keeps its state, its requests and what it drew on the map while another level is shown. */
export function Panel({name,shown,children}:{name:Level;shown:boolean;children:ReactNode}){
 return <div data-level={name} hidden={!shown}>{children}</div>;
}
