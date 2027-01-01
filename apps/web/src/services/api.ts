import type {Answer,Booking,CustomerBookingModel,ServiceChats,ServicesModel} from '@labouffe/ui/services';

/** One line of the person's own bookings. It does not say which provider's page it belongs to. */
export type BookingLine=Pick<Booking,'id'|'state'|'serviceName'|'startsAt'|'timeZone'>&{providerName?:string};
export type WorkPhoto={id:string;url:string};
/** Everything the services screens ask of Maps' own server, which passes it on. Maps keeps none of it. */
export interface MapsServices extends ServicesModel,CustomerBookingModel{
 bookings(past:boolean,page:number):Promise<Answer<{bookings:BookingLine[];more:boolean}>>;
 photos(provider:string):Promise<Answer<WorkPhoto[]>>;
 /** Opens the chat before a booking and gives the number of the enquiry. */
 ask(provider:string):Promise<Answer<string>>;
 wish(category:string,lat:number,lon:number):Promise<Answer<void>>;
 chats:ServiceChats;
 /** The same, for the work of one account. What it still wants to send when somebody else is signed in is not sent. */
 by(person:string):MapsServices;
 /** The server's time in milliseconds, as far as its answers have told it. */
 now():number;
}
/** What the requests need of the session controller. */
export type ServicesPort={getSnapshot:()=>{session:{authenticated:boolean;subject?:string}|null};mutationProof:()=>string};
