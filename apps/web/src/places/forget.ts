import type {StopRow} from '../directions/stops';
import {discardsAccountWork,type PrivateClearReason} from '../session-controller';

/** What stays on screen of one thing when private content is cleared. A saved place goes with its account; anything else
 * stays. A tab that is only hidden or offline keeps it, so that a phone put away does not lose the way home. */
export function kept<T extends {saved?:boolean}>(reason:PrivateClearReason,shown:T|null):T|null{
 return shown?.saved&&discardsAccountWork(reason)?null:shown;
}
/** The directions fields after a clear. Text without a chosen place goes as well: it may be what is left of a saved name. */
export function keptStops(reason:PrivateClearReason,rows:readonly StopRow[]):readonly StopRow[]{
 if(!discardsAccountWork(reason)||rows.every(r=>r.endpoint?!r.endpoint.saved:!r.text))return rows;
 return rows.map(r=>kept(reason,r.endpoint)?r:{key:r.key,endpoint:null,text:''});
}
