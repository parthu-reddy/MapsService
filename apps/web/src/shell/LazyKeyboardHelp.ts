import {lazyPanel} from '../LazyPanel';

export const KeyboardHelp=lazyPanel(()=>import('./KeyboardHelp').then(m=>m.KeyboardHelp),'Keyboard help');
