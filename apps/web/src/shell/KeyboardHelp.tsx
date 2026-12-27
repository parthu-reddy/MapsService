import type {ComponentProps} from 'react';
import {Modal,Switch} from '@labouffe/ui';
import {InThisView} from './InThisView';
import {LABEL} from './copy';

const KEYS:[string,string][]=[[LABEL.arrowKeys,LABEL.panTheMap],['+ and −',LABEL.zoom],[LABEL.shiftArrowKeys,LABEL.rotateAndTilt],['/',LABEL.search],['L',LABEL.layers],['G',LABEL.locateMe],['P',LABEL.dropAPinAt],['?',LABEL.showTheseShortcuts],['Escape',LABEL.closeOnePanelOn]];

/** Every key the map answers to, and what a pointer can reach on it as lists and buttons. The dialog takes focus, gives it back, and keeps its Escape to itself. */
export function KeyboardHelp({open,onClose,single,setSingle,view,dropAtCentre}:{view:ComponentProps<typeof InThisView>;dropAtCentre:()=>void;open:boolean;onClose:()=>void;single:boolean;setSingle:(on:boolean)=>void}){
 return <Modal open={open} onClose={onClose} title={LABEL.keyboardShortcuts} size="sm">
  <div className="keyboard-help">
   <dl>{KEYS.map(([key,does])=><div key={key}><dt><kbd>{key}</kbd></dt><dd>{does}</dd></div>)}</dl>
   <p>{LABEL.arrowKeysAndZoom}</p>
   <Switch label={LABEL.singleKeyShortcuts} checked={single} onChange={setSingle}>{LABEL.singleKeyShortcutsL}</Switch>
   <InThisView {...view}/>
   <button type="button" disabled={!view.ready} onClick={dropAtCentre}>{LABEL.dropPinAtMap}</button>
  </div>
 </Modal>;
}
