import {Button} from '@labouffe/ui';
import type {Selection} from '../map/selection';
import {LABEL} from './copy';

/** The features the map shows now, as buttons: the keyboard's way to everything a tap can reach. */
export function InThisView({ready,browse,items,inspect}:{ready:boolean;browse:()=>void;items:Selection[];inspect:(feature:Selection)=>void}){
 return <>
  <Button variant="secondary" fullWidth disabled={!ready} onClick={browse}>{LABEL.inThisView}</Button>
  <ul aria-label={LABEL.visiblePublicFeatures}>{items.map(f=><li key={f.ref}><button onClick={()=>inspect(f)} aria-label={'Inspect '+f.ref}>{String(f.properties.name??LABEL.unknownName)}<small>{f.ref}</small></button></li>)}</ul>
 </>;
}
