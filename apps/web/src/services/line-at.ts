import {checkSearchPage,discoveryRequest,type SearchPage} from '../map/discovery';
import type {ReleaseClient} from '../map/release';
import {LABEL} from '../shell/copy';

const LONGEST=200;
/** Words for a point of the map, for the person who has to find it. The nearest known address is only near, and it says so;
 * where none is known the point itself is written down. The provider is sent the exact point in any case. */
export async function lineAt([lon,lat]:[number,number],release?:ReleaseClient):Promise<string>{
 try{
  const page=checkSearchPage(await discoveryRequest<SearchPage>('reverse',new URLSearchParams({lon:String(lon),lat:String(lat),lang:'en'}),AbortSignal.timeout(8000),release));
  const nearest=page.features[0]?.label.text;
  if(nearest)return (LABEL.nearestAddress+' '+nearest).slice(0,LONGEST);
 }catch{/* the point itself is enough */}
 return lat.toFixed(5)+', '+lon.toFixed(5);
}
