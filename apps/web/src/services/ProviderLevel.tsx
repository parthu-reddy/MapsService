import {useEffect,useRef,useState} from 'react';
import {CornerUpRight} from 'lucide-react';
import {Button,Skeleton} from '@labouffe/ui';
import {ProviderDetails,useAnswer,type Provider} from '@labouffe/ui/services';
import {LABEL,COPY} from '../shell/copy';
import {Panel} from '../shell/Panel';
import {awayText} from '../shell/PlaceFace';
import type {MapsServices} from './api';
import {BookingPanel} from './BookingPanel';
import type {ServicesProps} from './ServicesLevel';
import {LateNotice} from './LateNotice';
import {Gone,Trouble} from './Trouble';
import {viewerZone} from './usePageSeen';

export type Inside=ServicesProps&{services:MapsServices;seen:boolean;onSimilar:(category?:string)=>void};
/** A booking opened from the list does not say whose page it belongs to, and needs none. */
const NOBODY=new Promise<never>(()=>{});
let trips=0;
/** The way to a point, which the page's own directions work out. The booking stays open beneath them. */
export const wayTo=(label:string,point:[number,number],saved=false)=>({endpoint:{label,id:'coordinate' as const,point,...(saved?{saved}:{})},destination:true,sequence:++trips});

/** One provider on the map: the shared page, and what only a map adds, which is how far it is and the way there. */
export function ProviderLevel(props:Inside){
 const {work,level,services,origin,onDirections,onGone,onSimilar}=props,{provider:chosen,visit}=work,id=chosen?.id??visit?.provider??'';
 const asked=useAnswer(()=>id?services.provider(id):NOBODY,[services,id]),provider=asked.state==='loading'&&asked.value?.providerId!==id?undefined:asked.state==='refused'?undefined:asked.value;
 const {learn}=work;
 useEffect(()=>{if(provider)learn({id,name:provider.name??'',rough:provider.rough,...(provider.lat!==undefined&&provider.lon!==undefined?{point:[provider.lon,provider.lat] as [number,number]}:{})});},[provider,id,learn]);
 // A provider that the live service does not know has left since the copy was made.
 const refused=asked.state==='refused',gone=asked.code==='NO_SUCH_PROVIDER';
 useEffect(()=>{if(gone)onGone(id);},[gone,id]);
 const [refusal,setRefusal]=useState<{id:string;words:string}|null>(null),onTop=useRef('');
 useEffect(()=>{onTop.current=level==='provider'?id:'';return()=>{onTop.current='';};},[level,id]);
 /** Whose page this is now, for an answer that comes later. */
 const whose=useRef(work.person);whose.current=work.person;
 async function question(){
  if(!work.signedIn){work.goOn({provider:id,ask:true});return;}
  setRefusal(null);
  const by=work.person,answer=await services.ask(id);
  // Whoever has gone on meanwhile is not called back. The chat is in the list of questions.
  if(onTop.current!==id||whose.current!==by)return;
  if(answer.ok)work.book({provider:id,enquiry:answer.value,name:provider?.name});else setRefusal({id,words:answer.words});
 }
 // The question that waited for the sign-in.
 const {asking,setAsking}=work,wanted=!!asking&&asking===id&&work.signedIn&&level==='provider';
 useEffect(()=>{if(wanted){setAsking(null);void question();}},[wanted]);
 /** What became of the last tap on "Book", for somebody who does not see it. */
 const [said,setSaid]=useState('');
 useEffect(()=>{if(level!=='booking')setSaid('');},[level]);
 const away=awayText(origin(),chosen?.point),visited=provider?.services?.some(s=>s.visitMode==='AT_PROVIDER')??!chosen?.rough;
 return <>
  <Panel name="provider" shown={level==='provider'}><div className="service-page service-provider">
   <LateNotice work={work} provider={id}/>
   {(away||chosen?.rough||visited)&&<div className="service-where">{away&&<p>{away}</p>}{chosen?.rough&&<p>{COPY.services.about}</p>}{chosen?.point&&visited&&!chosen.rough&&<Button variant="outline" icon={<CornerUpRight size={18}/>} onClick={()=>onDirections(wayTo(chosen.name||LABEL.provider,chosen.point!))}>{LABEL.directions}</Button>}</div>}
   {gone?<Gone onOthers={()=>onSimilar()}/>
    :refused?<Trouble words={asked.words??COPY.services.failed} again={asked.again}/>
    :!provider?<div role="status" aria-label={LABEL.waitAMoment}><Skeleton className="service-waiting"/></div>
    :<ProviderDetails key={id} model={services} provider={provider} viewerTimeZone={viewerZone()} onContinue={(offer,startsAt)=>work.goOn({provider:id,offering:offer.offeringId,startsAt})} onSimilar={onSimilar}>
     <div><Button variant="outline" onClick={()=>void question()}>{LABEL.askQuestion}</Button>{refusal?.id===id&&<p role="alert">{refusal.words}</p>}</div>
     {work.signedIn&&<WorkPhotos services={services} provider={provider}/>}
    </ProviderDetails>}
  </div></Panel>
  <p role="status" className="visually-hidden">{said}</p>
  <Panel name="booking" shown={level==='booking'}>{visit&&<BookingPanel key={visit.booking??visit.enquiry??visit.offering??''} {...props} visit={visit} provider={provider} trouble={refused?asked.words:undefined} gone={gone} again={asked.again} onSaid={setSaid}/>}</Panel>
 </>;
}

/** Maps shows no picture of another host (the rules of its page), so each photo opens on its own. */
function WorkPhotos({services,provider}:{services:MapsServices;provider:Provider}){
 const photos=useAnswer(()=>services.photos(provider.providerId!),[services,provider.providerId]);
 // Their addresses are good for a quarter of an hour.
 const {again}=photos;
 useEffect(()=>{if(!photos.value?.length)return;const timer=setTimeout(again,14*60_000);return()=>clearTimeout(timer);},[photos.value,again]);
 if(!photos.value?.length)return null;
 return <section aria-label={LABEL.photosOfWork}><h3>{LABEL.photosOfWork}</h3><p className="service-photos">{photos.value.map((photo,i)=><a key={photo.id} href={photo.url} target="_blank" rel="noreferrer">Photo {i+1}</a>)}</p></section>;
}
