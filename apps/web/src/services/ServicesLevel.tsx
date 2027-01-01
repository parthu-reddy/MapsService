import {useEffect,useMemo,useRef,useState} from 'react';
import {Button,Skeleton,Surface} from '@labouffe/ui';
import {ProviderCard,SearchHint,ServiceFilters,useAnswer,type ProviderSummary,type ServiceSearch} from '@labouffe/ui/services';
import '@labouffe/ui/services.css';
import './services.css';
import type {Map as MapGL} from 'maplibre-gl';
import type {EndpointChoice} from '../map/discovery';
import type {ReleaseClient} from '../map/release';
import type {Places} from '../places/usePlaces';
import {lazyPanel} from '../LazyPanel';
import {useSession} from '../Session';
import {Panel} from '../shell/Panel';
import type {Origin} from '../shell/PlaceFace';
import type {Level} from '../shell/navigation';
import {COPY,LABEL} from '../shell/copy';
import {uncoverOne} from '../map/uncover';
import {madeRoom,uncovered} from '../map/camera';
import {createServices} from './requests';
import {Trouble} from './Trouble';
import {usePageSeen,viewerZone} from './usePageSeen';
import {asPlaces,useProviderSearch,whatIsAsked} from './useProviderSearch';
import type {Services} from './useServices';
import {YourBookings} from './YourBookings';

const ProviderLevel=lazyPanel(()=>import('./ProviderLevel').then(m=>m.ProviderLevel),LABEL.theProvider,()=><Skeleton className="service-waiting"/>);
const SIGN_UP='https://labouffe.in/provider-application';
/** What the services panels need of the page around them. */
export type ServicesProps={work:Services;level:Level;map:MapGL|null;release?:ReleaseClient;places:Places;origin:()=>Origin;onDirections:(choice:EndpointChoice)=>void;
 /** The sheet covers the whole map, and makes way when it is asked to. */
 covered:boolean;showMap:()=>void;coverMap:()=>void;onGone:(provider:string)=>void};

/** Everything that opens from the "Services" chip: the filters and the list here, the provider and the booking in a part of
 * their own. What the list shows is on the map as well, in place of the copy. */
export function ServicesLevel(props:ServicesProps){
 const {controller}=useSession(),{work,level,map}=props;
 const services=useMemo(()=>createServices(controller),[controller]);
 const [search,setSearch]=useState<ServiceSearch>({}),seen=usePageSeen(),shown=level==='services';
 // Only while the list is open: a card that opens moves the map too, and must not change the list behind it.
 const where=useMiddle(map,shown),found=useProviderSearch(services,search,where),{list}=found;
 const categories=useAnswer(()=>services.categories(),[services]);
 const {on,setLive}=work;
 // Without an answer the pins of the copy stay on the map.
 useEffect(()=>{setLive(on&&list?asPlaces(list):null);},[on,list,setLive]);
 // A new question whose providers all lie outside the map brings the first one into sight. A moved map stays where it was put.
 const question=JSON.stringify(search),looked=useRef('');
 useEffect(()=>{
  if(!map||!shown||!list||found.busy||looked.current===question)return;
  looked.current=question;
  uncoverOne(map,asPlaces(list).map(p=>p.point));
 },[map,shown,list,found.busy,question]);
 const [now,setNow]=useState(()=>services.now());
 useEffect(()=>{if(!shown||!seen)return;setNow(services.now());const timer=setInterval(()=>setNow(services.now()),30_000);return()=>clearInterval(timer);},[shown,seen,services]);
 const chosen=(p:ProviderSummary)=>({id:p.providerId!,name:p.name??'',rough:p.rough,...(p.lat!==undefined&&p.lon!==undefined?{point:[p.lon,p.lat] as [number,number]}:{})});
 /** Straight into booking. Going back from there leads to the provider, as it does for everybody else. */
 const book=(p:ProviderSummary,startsAt?:string)=>{work.show(chosen(p));work.goOn({provider:p.providerId!,offering:p.service?.offeringId,startsAt,chooseTime:!startsAt});};
 const nameOf=(code:string)=>categories.value?.find(c=>c.code===code)?.name??code,asked=whatIsAsked(search),own=work.signedIn&&<YourBookings key={work.person} services={services} shown={shown&&seen} onOpen={work.book}/>;
 return <>
  <Panel name="services" shown={shown}><div className="services-list">
   <ServiceFilters value={search} onChange={setSearch} categories={categories.value??[]}/>
   {categories.words&&!found.words&&<Trouble words={categories.words} again={categories.again}/>}
   {!asked&&own}
   {!asked&&!categories.words&&<Surface className="services-ask"><p>{COPY.services.what}</p><div>{categories.value?.map(c=><Button key={c.code} variant="outline" onClick={()=>setSearch({...search,category:c.code})}>{c.name}</Button>)}</div></Surface>}
   {asked&&<>
    <p className="services-around">{COPY.services.around}</p>
    {found.words&&<Trouble words={found.words} again={found.again}/>}
    <p role="status" className="visually-hidden">{list&&!found.busy?LABEL.providersShown+': '+list.length:COPY.services.searching}</p>
    {!list&&!found.words&&[0,1,2].map(n=><ProviderCard key={n} provider={undefined} now={0} viewerTimeZone="UTC" onTime={nothing} onMoreTimes={nothing}/>)}
    {!!list?.length&&<ul aria-label={LABEL.services} aria-busy={found.busy||undefined}>{list.map(p=><li key={p.providerId}><ProviderCard provider={p} now={now} viewerTimeZone={viewerZone()} onTime={book} onMoreTimes={p=>book(p)} onOpen={p=>work.show(chosen(p))}/></li>)}</ul>}
    {found.after&&<Button variant="outline" fullWidth loading={found.loadingMore} onClick={found.showMore}>{LABEL.showMoreProviders}</Button>}
    {list?.length===0&&found.hint&&<SearchHint key={found.asked} hint={found.hint} search={search} onSearch={setSearch} nameOf={nameOf} onWish={work.signedIn&&where?()=>services.wish(search.category!,where.lat,where.lon):undefined}/>}
   </>}
   {asked&&own}
   <p className="services-offer"><a href={SIGN_UP} target="_blank" rel="noreferrer">{LABEL.offerServices}</a></p>
  </div></Panel>
  {(work.provider||work.visit)&&<div hidden={shown}><ProviderLevel {...props} onGone={id=>{props.onGone(id);found.drop(id);}} services={services} seen={seen} onSimilar={category=>{if(category)setSearch({category});work.list();}}/></div>}
 </>;
}
const nothing=()=>{};

/** The middle of the map, to about a kilometre: it may be where the visitor is, and the list is ordered by it, no more. */
function useMiddle(map:MapGL|null,follow:boolean){
 const read=()=>{if(!map)return null;const {lat,lng}=map.getCenter().wrap();return {lat:Number(lat.toFixed(2)),lon:Number(lng.toFixed(2))};};
 const [at,setAt]=useState(read),moved=useRef(true),byCard=useRef(false);
 useEffect(()=>{
  if(!map)return;
  const look=()=>{moved.current=false;const next=read();setAt(old=>old?.lat===next?.lat&&old?.lon===next?.lon?old:next);};
  // A move that only brings a pin into sight is not the visitor's, and asks nothing new; nor does the room that the sheet
  // makes or takes, once such a move has been made or while a card is open.
  const onMove=(event:object)=>{
   if(uncovered(event)){byCard.current=true;return;}
   if(madeRoom(event)){if(byCard.current||!follow)return;}else byCard.current=false;
   moved.current=true;if(follow)look();
  };
  if(follow&&moved.current)look();
  map.on('moveend',onMove);return()=>{map.off('moveend',onMove);};
 },[map,follow]);
 return at;
}
