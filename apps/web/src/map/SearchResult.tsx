import type {ReleaseClient} from './release';
import type {SearchFeature,SearchPage} from './discovery';

const PARTS:Record<string,string>={'addr:housenumber':'House number','addr:street':'Street','addr:city':'City','addr:state':'State','addr:postcode':'Postal code'};
export function AddressList({address}:{address:SearchFeature['address']}){
 return <dl>{Object.entries(address).map(([k,v])=><div key={k}><dt>{PARTS[k]??k.replace(/^addr:/,'').replace(/_/g,' ')}</dt><dd>{v}</dd></div>)}</dl>;
}
/** Where a page of source results came from, and what nobody has checked about it. */
export function SearchProvenance({page,release,countrySearch}:{page:SearchPage;release?:ReleaseClient;countrySearch:boolean}){
 return <><p className="search-provenance">Source: {page.release.source_id}<br/>Release: {page.release.release_id}<br/>Index: {page.release.index_release}<br/>Search source date: {(!countrySearch?release?.pin?.source_times?.search:undefined)??page.release.source_effective_at??'Unknown'}<br/>{release?.pin?.synthetic===false?(countrySearch?'OpenStreetMap development extract · source coverage and address review pending':'OpenStreetMap regional development data · source admission pending'):'Synthetic candidate · not admitted for production'}</p><p>Confidence unassessed · ambiguity unresolved · address unverified.</p></>;
}
