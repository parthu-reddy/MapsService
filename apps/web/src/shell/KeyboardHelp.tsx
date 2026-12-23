import {Modal,Switch} from '@labouffe/ui';

const KEYS:[string,string][]=[['Arrow keys','Pan the map'],['+ and −','Zoom'],['Shift + arrow keys','Rotate and tilt'],['/','Search'],['L','Layers'],['G','Locate me'],['P','Drop a pin at the map centre'],['?','Show these shortcuts'],['Escape','Close one panel; on Explore, clear your location']];

/** Every key the map answers to. The dialog takes focus, gives it back, and keeps its Escape to itself. */
export function KeyboardHelp({open,onClose,single,setSingle}:{open:boolean;onClose:()=>void;single:boolean;setSingle:(on:boolean)=>void}){
 return <Modal open={open} onClose={onClose} title="Keyboard shortcuts" size="sm">
  <div className="keyboard-help">
   <dl>{KEYS.map(([key,does])=><div key={key}><dt><kbd>{key}</kbd></dt><dd>{does}</dd></div>)}</dl>
   <p>Arrow keys and zoom work while the map has focus.</p>
   <Switch label="Single-key shortcuts" checked={single} onChange={setSingle}>Single-key shortcuts ( / L G P ? )</Switch>
  </div>
 </Modal>;
}
