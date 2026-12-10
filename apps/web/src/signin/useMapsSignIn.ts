import {useMemo,useSyncExternalStore,type FormEvent} from 'react';
import type {OtpSignInModel} from '@labouffe/ui';
import {MapsSignIn,type SignInPort} from './maps-sign-in';

// The OtpSignInModel the shared sheet renders, over Maps' cookie/CSRF session. No Dev autofill: identity-maps runs
// with DEV_OTP_ENABLED=false, so Maps never offers the labouffe.in development code lookup.
export function useMapsSignIn(port:SignInPort){
 const signIn=useMemo(()=>new MapsSignIn(port),[port]);
 const state=useSyncExternalStore(signIn.subscribe,signIn.getSnapshot);
 const model:OtpSignInModel={
  phoneNumber:state.phoneNumber,setPhone:signIn.setPhone,otpCode:state.otpCode,setOtpCode:signIn.setOtpCode,
  otpSent:state.otpSent,loading:state.loading,error:state.error,
  sendOtp:(event:FormEvent)=>{event.preventDefault();void signIn.sendOtp();},
  verifyOtp:(event:FormEvent)=>{event.preventDefault();void signIn.verifyOtp();},
  resendOtp:()=>void signIn.resendOtp(),back:signIn.back,
  showSessionModal:state.showSessionModal,setShowSessionModal:signIn.setShowSessionModal,
  sessionChoices:state.sessionChoices,onReplaceSession:id=>signIn.replaceSession(id),
 };
 return {open:state.open,model,start:()=>void signIn.open(),cancel:signIn.cancel,dismiss:signIn.dismiss};
}
