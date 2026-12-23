import type {ComponentType,ReactNode} from 'react';
import {lazyLoad} from './lazy-panel';
import {LABEL} from './shell/copy';

export function lazyPanel<P extends object>(load:()=>Promise<ComponentType<P>>,what:string,fallback?:(props:P)=>ReactNode,loaded?:()=>ComponentType<P>|null){
 return lazyLoad(load,retry=><div><p role="alert">{what} could not be loaded. If retrying does not help, reload the page.</p><button onClick={retry}>{LABEL.retryLoading}</button></div>,fallback,loaded);
}
