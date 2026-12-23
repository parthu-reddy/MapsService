// The engineering panels beside the map, each in its own chunk, fetched when the workspace shows it.
import {lazyPanel} from '../LazyPanel';

export const SavedRoutes=lazyPanel(()=>import('../directions/SavedRoutes').then(m=>m.SavedRoutes),'Saved routes');
export const RelationsPanel=lazyPanel(()=>import('./RelationsPanel').then(m=>m.RelationsPanel),'Area comparison');
export const AnalysisPanel=lazyPanel(()=>import('./AnalysisPanel').then(m=>m.AnalysisPanel),'Routing analyses');
