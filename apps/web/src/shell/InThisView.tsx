import {Button} from '@labouffe/ui';
import type {Selection} from '../map/selection';

/** The features the map shows now, as buttons: the keyboard's way to everything a tap can reach. */
export function InThisView({ready,browse,items,inspect}:{ready:boolean;browse:()=>void;items:Selection[];inspect:(feature:Selection)=>void}){
 return <>
  <Button variant="secondary" fullWidth disabled={!ready} onClick={browse}>In this view</Button>
  <ul aria-label="Visible public features">{items.map(f=><li key={f.ref}><button onClick={()=>inspect(f)} aria-label={'Inspect '+f.ref}>{String(f.properties.name??'Unknown name')}<small>{f.ref}</small></button></li>)}</ul>
 </>;
}
