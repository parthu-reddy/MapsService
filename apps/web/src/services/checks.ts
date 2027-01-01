// What an answer must be before a screen is drawn from it. Only what the screens read without asking is demanded; whatever
// else the server adds is left alone, so that it may grow.
type Check=(value:unknown)=>boolean;
const text:Check=v=>typeof v==='string',flag:Check=v=>typeof v==='boolean',whole:Check=v=>Number.isSafeInteger(v),number:Check=v=>Number.isFinite(v);
const instant:Check=v=>typeof v==='string'&&!Number.isNaN(Date.parse(v));
const zone:Check=v=>{try{return typeof v==='string'&&!!new Intl.DateTimeFormat('en',{timeZone:v});}catch{return false;}};
const list=(each:Check):Check=>v=>Array.isArray(v)&&v.length<=1000&&v.every(each);
const maybe=(check:Check):Check=>v=>v===undefined||check(v);
const has=(shape:Record<string,Check>):Check=>v=>typeof v==='object'&&v!==null&&!Array.isArray(v)&&Object.entries(shape).every(([key,check])=>check((v as Record<string,unknown>)[key]));
const id=text;

export const categories=list(has({code:text,name:text}));
const offer=has({name:maybe(text),offeringId:maybe(id),priceWords:maybe(text),firstStarts:maybe(list(instant)),nextFreeAt:maybe(instant)});
export const searchPage=has({providers:maybe(list(has({providerId:id,name:text,service:maybe(offer),timeZone:maybe(zone),languages:maybe(list(text)),lat:maybe(number),lon:maybe(number)}))),after:maybe(text),
 hint:maybe(has({categories:maybe(list(text)),nextFreeDay:maybe(instant),loosen:maybe(list(has({filter:maybe(text)})))}))});
export const provider=has({providerId:id,name:text,services:maybe(list(offer)),timeZone:maybe(zone),languages:maybe(list(text)),lat:maybe(number),lon:maybe(number),registrations:maybe(list(has({})))});
export const freeTimes=has({timeZone:maybe(zone),days:maybe(list(has({day:maybe(text),starts:maybe(list(has({at:maybe(instant),wall:maybe(text)})))})))});
export const booking=has({id,version:whole,state:text,actions:list(text),serviceName:text,providerName:text,providerId:id,offeringId:id,startsAt:instant,timeZone:zone,visitMode:text,limit:maybe(instant),
 price:has({words:text,howToPay:text}),cancelRule:has({words:text}),providerPlace:maybe(has({lat:number,lon:number}))});
export const bookings=has({more:flag,bookings:list(has({id,state:text,serviceName:text,providerName:maybe(text),startsAt:instant,timeZone:zone}))});
export const photos=list(has({id,url:text}));
export const enquiry=has({id});
export const chat=has({sessionId:id,writable:flag,participants:maybe(list(has({entityId:text})))});
const said=has({seq:whole,content:maybe(text),fileId:maybe(id)});
export const message=said;
export const history=has({hasMore:flag,messages:list(said)});
export const chatFile=has({url:v=>typeof v==='string'&&/^https:\/\//.test(v)});
export const inbox=has({chatsWithUnread:whole,hasMore:flag,chats:list(has({sessionType:text,referenceId:text,unread:whole}))});
export const anything:Check=()=>true;
export type {Check};
