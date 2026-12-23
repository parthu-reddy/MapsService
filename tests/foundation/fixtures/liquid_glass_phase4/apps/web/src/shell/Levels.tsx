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
  <Panel {...panel('results')}><BoundarySearch/><CanonicalFeature/></Panel>
  <Panel {...panel('place')}><PlaceCard name="x"/></Panel>
  <Panel {...panel('pin')}><WhatsHere/></Panel>
  <Panel {...panel('pin-code')}><PostalExplorer/></Panel>
  <Panel {...panel('directions')}><RoutePanel/><SavedRoutePanel/><AnalysisPanel/></Panel>
  <Panel {...panel('layers')}><LayersSheet/></Panel>
  <Panel {...panel('account')}><Account/><RelationsPanel/></Panel>
  <Panel {...panel('studio')}><RoadPanel/><AreaStudio/></Panel>
 </Sheet>;
}
