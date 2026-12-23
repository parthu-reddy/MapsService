import type {ReleaseClient} from './release';
import type {SearchFeature,SearchPage} from './discovery';
import {LABEL} from '../shell/copy';

const PARTS:Record<string,string>={'addr:housenumber':LABEL.houseNumber,'addr:street':LABEL.street,'addr:city':LABEL.city,'addr:state':LABEL.state,'addr:postcode':LABEL.postalCode};
export function AddressList({address}:{address:SearchFeature['address']}){
 return <dl>{Object.entries(address).map(([k,v])=><div key={k}><dt>{PARTS[k]??k.replace(/^addr:/,'').replace(/_/g,' ')}</dt><dd>{v}</dd></div>)}</dl>;
}
/** Where a page of source results came from, and what nobody has checked about it. */
export function SearchProvenance({page,release,countrySearch,overture=false}:{overture?:boolean;page:SearchPage;release?:ReleaseClient;countrySearch:boolean}){
 return <><p className="search-provenance">Source: {overture?LABEL.overturePlaces:page.release.source_id}<br/>Release: {page.release.release_id}<br/>Index: {page.release.index_release}{!overture&&<><br/>Search source date: {(!countrySearch?release?.pin?.source_times?.search:undefined)??page.release.source_effective_at??LABEL.unknown}<br/>{release?.pin?.synthetic===false?(countrySearch?LABEL.openstreetmapDevelopmentExtractSource:LABEL.openstreetmapRegionalDevelopmentData):LABEL.syntheticCandidateNotAdmitted}</>}</p><p>{LABEL.confidenceUnassessedAmbiguityUnresolved}</p></>;
}
