import {useCallback,useEffect,useMemo,useRef,useState} from 'react';
import {CornerUpRight} from 'lucide-react';
import {AlertBanner,Button,Skeleton} from '@labouffe/ui';
import {BookingDetails,BookingSteps,customerCommands,ServiceChat,whenWords,type Booking,type BookingDraft,type Provider,type SavedPlace,type ServiceChatKind} from '@labouffe/ui/services';
import {COPY,LABEL} from '../shell/copy';
import {loadTyped,saveTyped,type Typed,type Visit} from './kept';
import {lineAt} from './line-at';
import {wayTo,type Inside} from './ProviderLevel';
import {LateNotice} from './LateNotice';
import {Gone,Trouble} from './Trouble';
import {viewerZone} from './usePageSeen';

const STARRED=5,FIRST_WAIT_MS=4_000,LONGEST_WAIT_MS=30_000;
/** Maps has no line that brings a message at once, so it asks: often while something comes, seldom while nothing does. */
export const chatWait=(quiet:number)=>Math.min(FIRST_WAIT_MS*2**quiet,LONGEST_WAIT_MS);
/** It was answered, but nobody comes. */
const ENDED=new Set<Booking['state']>(['EXPIRED','DECLINED','CANCELLED']);
type Props=Inside&{visit:Visit;provider?:Provider;/** Why there is no provider. */trouble?:string;/** They have left since. */gone?:boolean;again:()=>void;/** Says aloud what became of a booking. */onSaid:(words:string)=>void};

/** The booking level: the steps, the booking itself or a question to the provider. Everything here belongs to one account. */
export function BookingPanel(props:Props){
 const {work,visit}=props,services=useMemo(()=>work.person?props.services.by(work.person):props.services,[props.services,work.person]);
 const typing=!visit.booking&&!visit.enquiry;
 if(work.unsure)return <div className="service-page"><p role="status">{typing?COPY.services.checking:COPY.services.checkingWho}</p></div>;
 if(!work.person)return <div className="service-page"><AlertBanner variant="info">{typing?COPY.services.signInToBook:COPY.services.signInToSee}</AlertBanner><Button onClick={()=>work.goOn(visit)}>{LABEL.signIn}</Button></div>;
 return <>
  {work.hidden&&<p role="status">{COPY.services.checking}</p>}
  {/* It stays while the sign-in is checked, so that nothing typed is lost, but nobody sees it meanwhile. */}
  <div className="service-page" hidden={work.hidden}>{visit.booking?<Booked {...props} services={services} id={visit.booking}/>:visit.enquiry?<Chat {...props} services={services} kind="SERVICE_ENQUIRY" about={visit.enquiry} zone={props.provider?.timeZone??viewerZone()}/>:<Steps {...props} services={services} person={work.person}/>}</div>
 </>;
}

function Steps({work,visit,provider,trouble,gone,again,services,places,map,release,covered,showMap,coverMap,level,onSimilar,onSaid,person}:Props&{person:string}){
 const offering=visit.offering??'';
 const [typed,setTyped]=useState<Typed>(()=>loadTyped(person,offering)),latest=useRef(typed),here=useRef(true);
 useEffect(()=>{here.current=true;return()=>{here.current=false;};},[]);
 const keep=useCallback((more:Typed)=>{latest.current={...latest.current,...more};saveTyped(person,offering,latest.current);},[person,offering]);
 // The time that was pressed is in the draft from now on. A reload must not go back to it.
 const {settle}=work,onDraft=useCallback((draft:BookingDraft)=>{keep({draft});settle({provider:visit.provider,offering});},[keep,settle,visit.provider,offering]);
 const saved=useMemo(()=>[places.home,places.work,...places.starred.slice(0,STARRED)].flatMap((p):SavedPlace[]=>p?[{id:p.id,name:p.kind==='home'?LABEL.home:p.kind==='work'?LABEL.work:LABEL.starred,line:p.label,lon:p.point[0],lat:p.point[1]}]:[]),[places.home,places.work,places.starred]);
 const [looking,setLooking]=useState(false),{aiming,setAiming}=work,asks=useRef<HTMLDivElement>(null),page=useRef<HTMLDivElement>(null);
 useEffect(()=>()=>setAiming(false),[setAiming]);
 useEffect(()=>{if(aiming)asks.current?.scrollIntoView?.({block:'start'});},[aiming,covered]);
 // The button that was pressed is gone each time, so the focus goes on to what took its place.
 const aimed=useRef(false);
 useEffect(()=>{if(aiming)asks.current?.focus({preventScroll:true});else if(aimed.current)page.current?.querySelector<HTMLElement>('h2[tabindex="-1"]')?.focus();aimed.current=aiming;},[aiming]);
 // On a phone the steps cover the map, so it is shown first, and the steps come back afterwards: the last one must be read whole.
 const lowered=useRef(false),open=useRef(level),choice=useRef(0);open.current=level;
 function chooseOnMap(){lowered.current=covered;setAiming(true);showMap();}
 /** Also for a point that is still being looked up: its answer then counts for nothing. */
 function endChoice(){choice.current++;setLooking(false);setAiming(false);if(lowered.current&&open.current==='booking')coverMap();lowered.current=false;}
 async function takePoint(){
  if(!map||looking)return;
  if(covered){lowered.current=true;showMap();return;}
  const {lng,lat}=map.getCenter().wrap(),lon=Number(lng.toFixed(6)),north=Number(lat.toFixed(6));
  const mine=choice.current;setLooking(true);
  const line=await lineAt([lon,north],release);
  if(!here.current||mine!==choice.current)return;
  const point={id:'map:'+lon+','+north,name:LABEL.pointOnMap,line,lon,lat:north};
  endChoice();keep({point});setTyped(old=>({...old,point}));
 }
 const offer=provider?.services?.find(one=>one.offeringId===offering);
 if(gone&&!provider)return <Gone onOthers={()=>onSimilar()}/>;
 if(trouble&&!provider)return <Trouble words={trouble} again={again}/>;
 if(!provider)return <div role="status" aria-label={LABEL.waitAMoment}><Skeleton className="service-waiting"/></div>;
 if(!offer)return <><AlertBanner variant="warning">{COPY.services.notOffered}</AlertBanner><Button onClick={()=>onSimilar()}>{LABEL.lookForOthers}</Button></>;
 const wanted=typed.point?[...saved,typed.point]:saved;
 return <div ref={page} className="service-steps">
  <LateNotice work={work} provider={visit.provider}/>
  {aiming&&<div ref={asks} tabIndex={-1} role="group" aria-label={LABEL.chooseOnMap} className="service-aim"><p role="status">{COPY.services.addPoint}</p><Button variant="outline" loading={looking} onClick={()=>void takePoint()}>{looking?LABEL.lookingUpTheAddress:LABEL.useMapMiddle}</Button><Button variant="ghost" onClick={endChoice}>{LABEL.cancel}</Button></div>}
  <BookingSteps model={services} provider={provider} offer={offer} savedPlaces={wanted} person={{name:''}} viewerTimeZone={viewerZone()} now={services.now} draft={typed.draft} startsAt={visit.startsAt} chooseTime={visit.chooseTime}
   onDraft={onDraft} onAddPlace={map&&!aiming?chooseOnMap:undefined} addPlaceWords={LABEL.chooseOnMap} addedPlace={typed.point}
   onBooked={booking=>{saveTyped(person,offering,null);const words=booking.state==='REQUESTED'?LABEL.bookingSent:ENDED.has(booking.state)?LABEL.bookingEnded:LABEL.booked;if(!here.current){work.arrived(person,visit.provider,offering,booking.id,words);return;}settle({provider:visit.provider,booking:booking.id});
    // The button that was pressed is gone, so the focus goes to the title of the sheet.
    onSaid(words);document.getElementById('map-panel')?.focus();}} onSimilar={()=>onSimilar(offer.categoryCode)}/>
 </div>;
}

/** One booking, with its chat, and the way there once it is sure and the customer is the one who travels. The exact point
 * may be somebody's home and was told to this account, so it leaves the directions with it, as a saved place does. */
function Booked(props:Props&{id:string}){
 const {id,work,level,services,seen,onSimilar,onDirections}=props,[booking,setBooking]=useState<Booking>();
 const load=useCallback(async(id:string)=>{const answer=await services.booking(id);if(answer.ok)setBooking(answer.value);return answer;},[services]);
 const commands=useMemo(()=>customerCommands(services),[services]);
 const visible=seen&&level==='booking'&&!work.hidden,now=useNow(services.now,visible);
 const to=booking&&(booking.state==='CONFIRMED'||booking.state==='IN_PROGRESS')&&booking.visitMode==='AT_PROVIDER'?booking.providerPlace:undefined;
 return <>
  {to&&<Button variant="outline" icon={<CornerUpRight size={18}/>} onClick={()=>onDirections(wayTo(booking!.providerName,[to.lon,to.lat],true))}>{LABEL.directions}</Button>}
  <BookingDetails bookingId={id} side="CUSTOMER" load={load} commands={commands} freeTimes={services.freeTimes} now={now} visible={visible} viewerTimeZone={viewerZone()} onSimilar={onSimilar}
   chat={booking=><Chat {...props} kind="SERVICE_BOOKING" about={booking.id} zone={booking.timeZone}/>}/>
 </>;
}
function Chat({kind,about,zone,services,work,seen,level}:Props&{kind:ServiceChatKind;about:string;zone:string}){
 return <ServiceChat kind={kind} referenceId={about} timeZone={zone} chats={services.chats} myId={work.person??undefined} visible={seen&&level==='booking'&&!work.hidden} messageTime={at=>at?whenWords(at,viewerZone()):''} askAgainMs={chatWait} photosAsLinks/>;
}
/** The server's time, told again every half minute while somebody looks. */
function useNow(read:()=>number,on:boolean){
 const [now,setNow]=useState(read);
 useEffect(()=>{if(!on)return;setNow(read());const timer=setInterval(()=>setNow(read()),30_000);return()=>clearInterval(timer);},[read,on]);
 return now;
}
