import {lazyPanel} from '../LazyPanel';
import {LABEL} from '../shell/copy';

/** Nothing of the services screens is loaded before somebody opens them, neither code nor stylesheet. */
export const ServicesLevel=lazyPanel(()=>import('./ServicesLevel').then(m=>m.ServicesLevel),LABEL.services);
