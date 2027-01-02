import {useEffect} from 'react';
import {useSession} from './Session';
import {AppLinks} from '@labouffe/ui';
import {mapsIdentity,sessionEndpoint} from './auth-lifecycle';
import {APPS} from './quiet-sign-in';
// The account control in the Maps header. There is one account for everything at labouffe.in: whoever is signed in to the
// app is signed in here (quiet-sign-in.ts), and "Sign in" goes to the app's own page and back.
/** `ask` counts the presses elsewhere that need an account, such as Save on a place card: each goes to the sign-in. `apps`: the menu of
 * the labouffe apps stands here, where the header has no room for it. */
export function Account({ask=0,apps=false}:{ask?:number;apps?:boolean}){
 const {session,message,controller}=useSession();
 const authenticated=!!session?.authenticated;
 useEffect(()=>{if(ask&&mapsIdentity&&session?.available&&!authenticated)void controller.signIn();},[ask]);
 return <>{apps&&<AppLinks current="maps" addresses={APPS}/>}<div className="account" aria-label="Account">
  {session?.available&&(authenticated?<><span>{session.mfa?'Signed in · MFA verified':'Signed in'}</span><button onClick={()=>void controller.logout()}>Sign out</button></>:mapsIdentity?<button onClick={()=>void controller.signIn()}>Sign in</button>:<form method="post" action={sessionEndpoint+'login'}><button type="submit">Sign in</button></form>)}
  {message&&<div className="account-notice"><span role="status">{message}</span><button onClick={()=>void controller.refresh()}>Check account</button>{controller.leaving()&&<button onClick={()=>void controller.logout()}>Retry sign out</button>}</div>}
 </div></>;
}
