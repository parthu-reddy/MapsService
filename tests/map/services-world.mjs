// The services screens of the page over a server that is played here: the real session, levels, requests and shared screens.
import {act,component,createElement,document,mount,press,settle,words,button,buttons} from './live.mjs';

export const P='11111111-1111-4111-8111-111111111111',O='22222222-2222-4222-8222-222222222222',B='33333333-3333-4333-8333-333333333333',E='44444444-4444-4444-8444-444444444444',ME='55555555-5555-4555-8555-555555555555',OTHER='66666666-6666-4666-8666-666666666666';
export const NOW='2027-01-01T00:00:00Z',TEN='2027-01-05T04:30:00Z',ELEVEN='2027-01-05T05:30:00Z';
export const offer={offeringId:O,name:'Tap repair',categoryCode:'PLUMBER',visitMode:'AT_CUSTOMER',instant:true,minutes:45,priceWords:'₹600',firstStarts:[TEN,ELEVEN],nextFreeAt:TEN};
export const card={providerId:P,name:'Asha Rao',service:offer,timeZone:'Asia/Kolkata',lat:12.975,lon:77.605,languages:['en']};
export const profile={providerId:P,name:'Asha Rao',services:[offer],timeZone:'Asia/Kolkata',lat:12.975,lon:77.605,languages:['en'],registrations:[]};
export const booking=(over={})=>({id:B,version:0,state:'HELD',actions:['CONFIRM','CANCEL'],serviceName:'Tap repair',categoryCode:'PLUMBER',providerId:P,providerName:'Asha Rao',offeringId:O,startsAt:TEN,endsAt:'2027-01-05T05:15:00Z',expectedStartAt:TEN,
 expectedEndAt:'2027-01-05T05:15:00Z',localStart:'2027-01-05T10:00',localEnd:'2027-01-05T10:45',timeZone:'Asia/Kolkata',minutes:45,visitMode:'AT_CUSTOMER',sensitive:false,limit:'2027-01-01T00:05:00Z',price:{words:'₹600',isFinal:true,howToPay:'Pay the provider directly'},
 cancelRule:{words:'Free until Mon 4 Jan',freeNow:true,freeUntil:'2027-01-04T04:30:00Z'},startCodeNeeded:true,waitsForCompany:false,...over});
export const confirmed=(over={})=>booking({state:'CONFIRMED',version:1,actions:['CANCEL','RESCHEDULE'],limit:undefined,...over});
const times=(...starts)=>({timeZone:'Asia/Kolkata',days:[{day:'2027-01-05',starts:starts.map(at=>({at,wall:at===TEN?'10:00':'11:00'}))}]});
/** An answer of the services as Maps passes it on; `refuse` is one of their refusals and `door` one of Maps' own. */
export const good=data=>({status:200,body:{success:true,message:'',data:asWritten(data),timestamp:NOW}});
/** The Java services write null for whatever is empty, so the answers here do too. */
const EMPTY=[[o=>'providers' in o,['after','hint']],[o=>'priceWords' in o,['nextFreeAt','firstStarts','pricePaise']],[o=>'actions' in o,['limit','person','place','providerPlace','suggestion','ended']],[o=>'seq' in o,['fileId','clientMessageId','title']],[o=>'chats' in o,['nextBefore','nextBeforeId']],[o=>'participants' in o,['blockedByMe','notWritableBecause','closesAt']],[o=>'services' in o,['about','registrations']]];
function asWritten(value){
 if(Array.isArray(value))return value.map(asWritten);if(typeof value!=='object'||value===null)return value;
 return {...Object.fromEntries(EMPTY.flatMap(([is,names])=>is(value)?names.map(name=>[name,null]):[])),...Object.fromEntries(Object.entries(value).filter(([,v])=>v!==undefined).map(([k,v])=>[k,asWritten(v)]))};
}
export const refuse=(errorCode,message,status=409)=>({status,body:{success:false,errorCode,message,timestamp:NOW}});
export const door=(status,code)=>({status,body:{code,message:'not for a visitor'}});
export const signedInAs=subject=>({available:true,authenticated:true,mfa:false,subject,authority:'java',csrf:'c'.repeat(43),expires_at:'2099-01-01T00:00:00Z'});
export const OUT={available:true,authenticated:false,mfa:false,csrf:'c'.repeat(43),challenge:'h'.repeat(43)};

const react=await import('./live.mjs').then(()=>import('node:module')).then(({createRequire})=>createRequire(new URL('../../apps/web/package.json',import.meta.url))('react'));
const [{SessionProvider,useSession},{useNavigation},{levelFor},{useServices},{ServicesLevel},{Panel},{createServices}]=await Promise.all(['Session.tsx','shell/useNavigation.ts','shell/navigation.ts','services/useServices.ts','services/LazyServices.tsx','shell/Panel.tsx','services/requests.ts'].map(component));

/** A visitor at the page. `answers` holds an answer, or a function that gives one, by "METHOD path". */
export async function visit(t,{session=OUT,start,answers={},places={starred:[]},covered=false,carry}={}){
 if(!carry){sessionStorage.clear();localStorage.clear();document.cookie='';}
 const asked=[],directions=[],gone=[],moves=new Set(),told={session};let page;
 const routes={'POST /marketplace/providers/search':good({total:1,providers:[card]}),['GET /marketplace/providers/'+P]:good(profile),'GET /marketplace/categories':good([{code:'PLUMBER',name:'Plumber'},{code:'YOGA',name:'Yoga'}]),
  ['GET /marketplace/providers/'+P+'/slots']:good(times(TEN,ELEVEN)),['GET /marketplace/providers/'+P+'/photos']:good([]),'GET /marketplace/bookings':good({bookings:[],more:false}),'GET /chat/inbox':good({chats:[],chatsWithUnread:0,hasMore:false}),
  'POST /marketplace/bookings':good(booking()),['POST /marketplace/bookings/'+B+'/confirm']:good(confirmed()),['POST /marketplace/bookings/'+B+'/cancel']:good(booking({state:'CANCELLED',actions:[]})),['GET /marketplace/bookings/'+B]:good(confirmed()),
  ...answers};
 t.mock.method(globalThis,'fetch',async(url,options={})=>{
  const {pathname,searchParams}=new URL(url,'http://maps.test'),path=pathname.replace('/api/v1',''),key=(options.method??'GET')+' '+path;
  // The app is asked who is signed in there. Here it is always nobody.
  if(path.endsWith('/maps-pass'))return new Response('{"success":true,"data":{"signedIn":false}}');
  if(path.startsWith('/session')||path.endsWith('/session'))return new Response(JSON.stringify(told.session));
  const body=typeof options.body==='string'?JSON.parse(options.body):options.body;
  asked.push({key,query:Object.fromEntries(searchParams),body,options});
  const route=routes[key],answer=typeof route==='function'?await route(body,Object.fromEntries(searchParams)):route;
  if(!answer)throw Error('nobody answers '+key);
  if(answer==='lost')throw new TypeError('fetch failed');
  return new Response(JSON.stringify(answer.body),{status:answer.status,headers:{Date:new Date(NOW).toUTCString()}});
 });
 t.mock.method(console,'info',()=>{});
 let middle={lat:12.9716,lng:77.5946};
 const map={getCenter:()=>({...middle,wrap(){return middle;}}),on:(e,run)=>moves.add(run),off:(e,run)=>moves.delete(run),project:([lon])=>({x:lon>78?900:lon<77?20:200,y:200}),getPadding:()=>({top:84,left:0,right:0,bottom:400}),getContainer:()=>({clientWidth:390,clientHeight:844}),getZoom:()=>14,easeTo(to,data){eased.push([to.center,data]);}},eased=[];
 if(!carry)globalThis.history={state:null,replaceState(state){this.state=state;},pushState(state){this.state=state;},go(){}};
 function Inside(){
  const heading=react.useRef(null),stage=react.useRef(null),held=react.useRef(null);
  const navigation=useNavigation(levelFor(start),heading,stage,()=>{},held),{controller}=useSession(),[asks,setAsks]=react.useState(0),[reference,setReference]=react.useState();
  // Its pin is drawn by the map itself, which is not here.
  const work=useServices({map:null,start,onSelection:setReference,navigation,signIn:()=>{setAsks(n=>n+1);navigation.open('account');}});
  page={navigation,work,controller,asks,reference};
  // As the page does: nothing of it is there before it is first opened.
  const level=navigation.level,kept=react.useRef(false);if(['services','provider','booking'].includes(level))kept.current=true;
  return createElement('main',null,createElement('h1',{id:'map-panel',ref:heading,tabIndex:-1},level),
   kept.current&&createElement(ServicesLevel,{work,level,map,places,origin:()=>null,onDirections:choice=>{directions.push(choice);navigation.open('directions');},covered:told.covered??covered,showMap:()=>{told.covered=false;redraw();},coverMap:()=>{told.covered=true;redraw();},onGone:id=>gone.push(id)}),
   createElement(Panel,{name:'account',shown:level==='account'},'account'),createElement(Panel,{name:'directions',shown:level==='directions'},'the way'));
 }
 let redraw=()=>{};
 function App(){const [,again]=react.useState(0);redraw=()=>again(n=>n+1);return createElement(SessionProvider,null,createElement(Inside));}
 const shown=await mount(App,{});for(let i=0;i<4;i++)await settle();
 const world={redraw:()=>redraw(),eased,told,asked,directions,gone,routes,page:()=>page,level:()=>page.navigation.level,
  questions:key=>asked.filter(a=>a.key.startsWith(key)),
  do:async run=>{await act(async()=>{await run(page);});await settle();await settle();},
  move:async(lat,lng,event={})=>{middle={lat,lng};await act(async()=>{for(const run of moves)run(event);});await settle();},
  become:async next=>{told.session=next;await act(async()=>{Object.assign(page.controller,{drawn:true,quietAt:0});await page.controller.refresh();});await settle();},
  open:async()=>{await world.do(p=>p.navigation.open('services'));for(let i=0;i<4;i++)await settle();},
  /** What the screens ask through. */services:()=>createServices(page.controller),
  end:shown.end};
 t.after(async()=>{await shown.end().catch(()=>{});});
 return world;
}
export {words,press,button,buttons,settle};
