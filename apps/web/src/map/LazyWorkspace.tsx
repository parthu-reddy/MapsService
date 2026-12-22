import {lazyPanel} from '../LazyPanel';

// The workspace brings MapLibre with it, so it has its own chunk. Ask for it as soon as this module runs, beside the
// startup request, so the page paints first and neither waits for the other.
let first:Promise<typeof import('./Workspace')>|null=import('./Workspace');
first.catch(()=>{/* The panel below reports it. */});
export const Workspace=lazyPanel(()=>{const module=first??import('./Workspace');first=null;return module.then(m=>m.Workspace);},'The map',()=><p role="status">Checking map availability…</p>);
