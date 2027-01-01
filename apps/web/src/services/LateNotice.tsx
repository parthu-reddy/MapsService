import {AlertBanner,Button} from '@labouffe/ui';
import {LABEL} from '../shell/copy';
import type {Services} from './useServices';

/** A booking that was answered after its steps were gone, told where the next one with the same provider would begin, so that
 * nobody books twice. It says who books whom, so nobody sees it once the session has ended. */
export function LateNotice({work,provider}:{work:Services;provider:string|undefined}){
 const {late}=work;
 return <div role="status" className="service-told">{late&&work.signedIn&&late.provider===provider&&<AlertBanner variant={late.words===LABEL.bookingEnded?'info':'success'}>{late.words} <Button variant="ghost" onClick={()=>work.book({provider,booking:late.booking})}>{LABEL.showBooking}</Button></AlertBanner>}</div>;
}
