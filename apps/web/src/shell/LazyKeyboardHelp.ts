import {lazyPanel} from '../LazyPanel';
import {LABEL} from './copy';

export const KeyboardHelp=lazyPanel(()=>import('./KeyboardHelp').then(m=>m.KeyboardHelp),LABEL.keyboardHelp);
