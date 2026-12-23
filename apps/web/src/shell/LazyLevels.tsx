import {lazyPanel} from '../LazyPanel';

export const Levels=lazyPanel(()=>import('./Levels').then(m=>m.Levels),'The map panels');
