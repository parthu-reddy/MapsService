import {lazyPanel} from './LazyPanel';

export const Inspector=lazyPanel(()=>import('./metadata/Inspector').then(m=>m.Inspector),'Metadata inspection');
