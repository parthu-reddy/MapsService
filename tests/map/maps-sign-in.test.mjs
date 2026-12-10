// Maps' driver for the shared labouffe sign-in (apps/web/src/signin/maps-sign-in.ts), over a fake SessionController
// port. The screen itself is @labouffe/ui's and is tested in FoodDeliveryAppUI; the protocol behind the port is
// session-controller.test.mjs. This file covers what sits between them: the flow, its validation, supersession of
// late answers, the session-limit choice and the privacy of its logs.
import {test,beforeEach} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
registerHooks({resolve(s,c,next){return next(c.parentURL?.includes('/apps/web/src/')&&/^\.\.?\//.test(s)&&!/\.[a-z]+$/.test(s)?s+'.ts':s,c);}});
const {MapsSignIn,PHONE_INVALID,OTP_INVALID,UNAVAILABLE}=await import('../../apps/web/src/signin/maps-sign-in.ts');

const PHONE='9876543210',CODE='123456';
let calls,answers,logs;
// Each port call takes the next answer: a value, an Error to throw, or a deferred {promise,resolve}.
function port(){
 const next=()=>{const a=answers.shift();if(a instanceof Error)return Promise.reject(a);if(a&&a.promise)return a.promise;return Promise.resolve(a);};
 return {
  beginSignIn(){calls.push(['begin']);return next();},
  signInOperation(operation,body){calls.push([operation,body]);return next();},
  cancelSignIn(){calls.push(['cancel']);},
 };
}
function deferred(){let resolve;const promise=new Promise(r=>{resolve=r;});return {promise,resolve};}
beforeEach(()=>{calls=[];answers=[];logs=[];console.info=line=>logs.push(String(line));});
async function signedUp(){const s=new MapsSignIn(port());answers.push('csrf');await s.open();return s;}

test('opening asks for a pre-login binding; an answer of null (another tab signed in) closes the sheet',async()=>{
 const s=new MapsSignIn(port());answers.push(null);
 await s.open();
 assert.deepEqual(calls,[['begin']]);
 assert.equal(s.getSnapshot().open,false);
 answers.push('csrf');await s.open();
 assert.equal(s.getSnapshot().open,true);
});

test('the number is digits only, ten at most, and an incomplete one is refused without a request',async()=>{
 const s=await signedUp();calls=[];
 s.setPhone('+91 98765-432109');
 assert.equal(s.getSnapshot().phoneNumber,'9198765432');
 s.setPhone('98765');await s.sendOtp();
 assert.equal(s.getSnapshot().error,PHONE_INVALID);
 assert.deepEqual(calls,[]);
});

test('a valid number requests a code, then the code signs in with the same number',async()=>{
 const s=await signedUp();calls=[];
 s.setPhone(PHONE);answers.push(null);await s.sendOtp();
 assert.equal(s.getSnapshot().otpSent,true);
 s.setOtpCode('12a34');await s.verifyOtp();
 assert.equal(s.getSnapshot().error,OTP_INVALID);
 s.setOtpCode('1234567');assert.equal(s.getSnapshot().otpCode,CODE);
 answers.push(null);await s.verifyOtp();
 assert.deepEqual(calls,[['otp',{phone_number:PHONE}],['login',{phone_number:PHONE,otp:CODE}]]);
 assert.equal(s.getSnapshot().loading,false);
});

test('at the session limit the person picks a session to replace, and the same code completes the sign-in',async()=>{
 const s=await signedUp();s.setPhone(PHONE);answers.push(null);await s.sendOtp();s.setOtpCode(CODE);calls=[];
 answers.push({code:'SESSION_LIMIT',sessions:[{id:'s-1',device:'Phone',os:'Android',browser:'Chrome'},{id:'s-2',device:'',os:'',browser:''}]});
 await s.verifyOtp();
 const state=s.getSnapshot();
 assert.equal(state.showSessionModal,true);
 assert.deepEqual(state.sessionChoices,[{id:'s-1',os:'Phone · Android',browser:'Chrome'},{id:'s-2',os:'Existing session',browser:''}]);
 answers.push(null);await s.replaceSession('s-2');
 assert.deepEqual(calls.at(-1),['login',{phone_number:PHONE,otp:CODE,replace_session_id:'s-2'}]);
});

test('a refusal shows the server message; anything else shows the generic message',async()=>{
 const s=await signedUp();s.setPhone(PHONE);
 answers.push(new Error('Too many attempts. Try again later.'));await s.sendOtp();
 assert.equal(s.getSnapshot().error,'Too many attempts. Try again later.');
 assert.equal(s.getSnapshot().otpSent,false);
 answers.push(new TypeError(''));await s.sendOtp();
 assert.equal(s.getSnapshot().error,UNAVAILABLE);
 assert.equal(s.getSnapshot().loading,false);
});

test('changing the number makes a late answer to the earlier request inert',async()=>{
 const s=await signedUp();s.setPhone(PHONE);
 const late=deferred();answers.push(late);
 const pending=s.sendOtp();
 assert.equal(s.getSnapshot().loading,true);
 s.back();late.resolve(null);await pending;
 assert.equal(s.getSnapshot().otpSent,false);
 assert.equal(s.getSnapshot().loading,false);
});

test('resending renews the binding first; if another tab finished meanwhile the sheet closes',async()=>{
 const s=await signedUp();s.setPhone(PHONE);answers.push(null);await s.sendOtp();s.setOtpCode('12');calls=[];
 answers.push('csrf-2',null);await s.resendOtp();
 assert.deepEqual(calls,[['begin'],['otp',{phone_number:PHONE}]]);
 assert.equal(s.getSnapshot().otpCode,'');
 answers.push(null);await s.resendOtp();
 assert.equal(s.getSnapshot().open,false);
});

test('cancel ends the attempt through the port; dismiss (signed in elsewhere) only closes',async()=>{
 const s=await signedUp();calls=[];
 s.dismiss();
 assert.deepEqual(calls,[]);assert.equal(s.getSnapshot().open,false);
 answers.push('csrf');await s.open();calls=[];
 s.cancel();
 assert.deepEqual(calls,[['cancel']]);assert.equal(s.getSnapshot().open,false);
});

test('failure logs carry fixed fields only, never the number, the code or the server message',async()=>{
 const s=await signedUp();s.setPhone(PHONE);answers.push(null);await s.sendOtp();s.setOtpCode(CODE);
 answers.push(new Error('number 9876543210 is blocked'));await s.verifyOtp();
 assert.equal(logs.length,1);
 const record=JSON.parse(logs[0]);
 assert.deepEqual(Object.keys(record).sort(),['elapsed_ms','error_kind','operation','run_id','stage']);
 assert.deepEqual([record.operation,record.stage,record.error_kind],['sign_in','login','refused']);
 assert.ok(!logs[0].includes(PHONE)&&!logs[0].includes(CODE)&&!logs[0].includes('blocked'));
});
