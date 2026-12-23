import {lazyPanel} from '../LazyPanel';
import {COPY,LABEL} from './copy';

// The shell brings MapLibre with it, so it has its own chunk. Ask for it as soon as this module runs, beside the
// startup request, so the page paints first and neither waits for the other.
type Module=typeof import('./Shell');
let arrived:Module|null=null;
let first:Promise<Module>|null=import('./Shell');
first.then(m=>{arrived=m;},()=>{/* The panel below reports it. */});
export const Shell=lazyPanel(()=>{const module=first??import('./Shell');first=null;return module.then(m=>m.Shell);},LABEL.theMap,()=><p role="status">{COPY.map.checking}</p>,()=>arrived&&arrived.Shell);
