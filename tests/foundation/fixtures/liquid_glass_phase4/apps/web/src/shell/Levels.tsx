import {Sheet} from '@labouffe/ui';
import {LayersSheet} from './LayersSheet';
import {Panel} from './Panel';
import {WhatsHere} from './WhatsHere';
import {PlaceCard} from './PlaceCard';
import {InThisView} from './InThisView';
export function Levels(){
 const panel=(name:string)=>({name});
 return <Sheet label="Map panel">
  <Panel {...panel('home')}><InThisView/><button>Drop pin at map centre</button></Panel>
  <Panel {...panel('results')}><SearchLevel/></Panel>
  <Panel {...panel('place')}><PlaceCard name="x"/><FoundPlaceCard/></Panel>
  <Panel {...panel('pin')}><WhatsHere/></Panel>
  <Panel {...panel('pin-code')}><PinLevel/></Panel>
  <Panel {...panel('directions')}><DirectionsLevel/></Panel>
  <Panel {...panel('layers')}><LayersSheet/></Panel>
  <Panel {...panel('account')}><Account/><YourPlaces/><SavedRoutes/></Panel>
  <Panel {...panel('studio')}><RoadPanel/><AreaStudio/><RelationsPanel/><AnalysisPanel/></Panel>
 </Sheet>;
}
