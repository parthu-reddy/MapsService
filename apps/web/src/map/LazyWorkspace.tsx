import {lazyPanel} from '../LazyPanel';

// The workspace brings MapLibre with it, so it has its own chunk. Ask for it as soon as this module runs, beside the
// startup request, so the page paints first and neither waits for the other.
type Module=typeof import('./Workspace');
let arrived:Module|null=null;
let first:Promise<Module>|null=import('./Workspace');
first.then(m=>{arrived=m;},()=>{/* The panel below reports it. */});
export const Workspace=lazyPanel(()=>{const module=first??import('./Workspace');first=null;return module.then(m=>m.Workspace);},'The map',()=><p role="status">Checking map availability…</p>,()=>arrived&&arrived.Workspace);
