import {lazyPanel} from '../LazyPanel';
import {LABEL} from './copy';

export const Levels=lazyPanel(()=>import('./Levels').then(m=>m.Levels),LABEL.theMapPanels);
