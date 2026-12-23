import {useEffect,useRef,useState} from 'react';
import {checkSearchPage,discoveryRequest,type SearchPage} from './discovery';
import type {ReleaseClient} from './release';
import {LABEL} from '../shell/copy';

/** Tile attributes are display data. Resolve details independently on this pin. */
export function CanonicalFeature({release,id,expected}:{release?:ReleaseClient;id:string;expected?:{release:string;index:string}}){
 const [page,setPage]=useState<SearchPage|null>(null),[message,setMessage]=useState(LABEL.sourceDetailHasNot),[busy,setBusy]=useState(false);
 const current=useRef<AbortController|null>(null),generation=useRef(0);
 useEffect(()=>{generation.current++;current.current?.abort();setPage(null);setBusy(false);setMessage(LABEL.sourceDetailHasNot);return()=>{generation.current++;current.current?.abort();};},[id,release,expected?.release,expected?.index]);
 async function load(){
  current.current?.abort();const abort=new AbortController();current.current=abort;const token=++generation.current;
  const started=performance.now(),run=crypto.randomUUID();let stage='request',cause='request_failed';
  setPage(null);setBusy(true);setMessage(LABEL.loadingSourceGeometryAnd);
  try{
   const response=await discoveryRequest<SearchPage>('features/'+id,new URLSearchParams({lang:'en'}),abort.signal,release);
   stage='source_validation';cause='source_invalid';const result=checkSearchPage(response);
   stage='selection_validation';cause='release_changed';
   if(expected&&(result.release.release_id!==expected.release||result.release.index_release!==expected.index))throw Error(LABEL.theSelectedSourceRelease);
   cause='feature_mismatch';if(result.features.length!==1||result.features[0].id!==id)throw Error(LABEL.sourceDetailDoesNot);
   if(token!==generation.current||abort.signal.aborted)return;
   setPage(result);setMessage(release?LABEL.sourceDetailLoadedFrom:LABEL.sourceDetailLoadedFromThe);
  }catch(error){if(token===generation.current&&!abort.signal.aborted){console.info(JSON.stringify({operation:'canonical_feature',stage,run_id:run,elapsed_ms:Math.max(0,Math.round(performance.now()-started)),cause}));setMessage(error instanceof Error?error.message:LABEL.sourceDetailIsUnavailable);}}
  finally{if(token===generation.current)setBusy(false);}
 }
 const feature=page?.features[0];
 return <section aria-label={LABEL.canonicalFeatureDetail}><h3>{LABEL.sourceFeature}</h3><button disabled={busy} onClick={()=>void load()}>{LABEL.loadSourceDetail}</button><p role="status" aria-label={LABEL.sourceFeatureStatus}>{message}</p>{feature&&<><dl><dt>{LABEL.sourceReference}</dt><dd>{feature.id}</dd><dt>{LABEL.sourceType}</dt><dd>{feature.osm_type??LABEL.overturePlace}</dd><dt>{LABEL.sourceName}</dt><dd>{feature.name?.trim()?feature.name:LABEL.unknownName}</dd><dt>{LABEL.sourceAddress}</dt><dd>{Object.keys(feature.address).length?Object.entries(feature.address).map(([key,value])=><span key={key}>{key}: {value}<br/></span>):LABEL.unknown}</dd><dt>{LABEL.sourceRelease}</dt><dd>{page!.release.release_id}</dd><dt>{LABEL.searchIndex}</dt><dd>{page!.release.index_release}</dd><dt>{LABEL.source}</dt><dd>{feature.osm_type?page!.release.source_id:LABEL.overturePlaces}</dd><dt>{LABEL.geometry}</dt><dd>{feature.geometry?.type??feature.geometry_status}</dd></dl><details><summary>{LABEL.sourceGeometryAndAttributes}</summary><pre>{JSON.stringify(feature,null,2)}</pre></details></>}</section>;
}
