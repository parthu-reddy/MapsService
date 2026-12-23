import {useEffect,useState} from 'react';
import {lazyPanel} from './LazyPanel';
import {useSession} from './Session';
import {mapsIdentity,sessionEndpoint} from './auth-lifecycle';
import {useMapsSignIn} from './signin/useMapsSignIn';
// The account control in the Maps header. Signing in uses the labouffe sign-in screen itself (@labouffe/ui, the
// same code as labouffe.in's login) as a full-screen sheet; Maps keeps its own cookie and CSRF session behind it.
// The sheet loads on the first open and then stays mounted, so its closing animation still plays.
const SignInSheet=lazyPanel(()=>import('./signin/Sheet').then(m=>m.default),'Sign-in');
/** `ask` counts the presses elsewhere that need an account, such as Save on a place card: each opens the sign-in. */
export function Account({ask=0}:{ask?:number}){
 const {session,message,controller}=useSession();
 const signIn=useMapsSignIn(controller);
 const authenticated=!!session?.authenticated;
 const [sheetLoaded,setSheetLoaded]=useState(false);
 useEffect(()=>{if(ask&&mapsIdentity&&session?.available&&!authenticated)signIn.start();},[ask]);
 useEffect(()=>{if(signIn.open)setSheetLoaded(true);},[signIn.open]);
 useEffect(()=>{if(authenticated)signIn.dismiss();},[authenticated,signIn.dismiss]);
 return <div className="account" aria-label="Account">
  {session?.available&&(authenticated?<><span>{session.mfa?'Signed in · MFA verified':'Signed in'}</span><button onClick={()=>void controller.logout()}>Sign out</button></>:mapsIdentity?<button disabled={signIn.open} onClick={signIn.start}>Sign in</button>:<form method="post" action={sessionEndpoint+'login'}><button type="submit">Sign in</button></form>)}
  {mapsIdentity&&sheetLoaded&&<SignInSheet open={signIn.open} onCancel={signIn.cancel} model={signIn.model} theme={document.documentElement.classList.contains('dark')?'dark':'light'}/>}
  {message&&<div className="account-notice"><span role="status">{message}</span><button onClick={()=>void controller.refresh()}>Check account</button>{mapsIdentity&&!authenticated&&<button onClick={()=>void controller.logout()}>Retry sign out</button>}</div>}
 </div>;
}
