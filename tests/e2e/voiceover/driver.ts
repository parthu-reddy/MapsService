// Real VoiceOver, real Safari and real Chrome. Guidepup's own start() is not used: it needs a downloaded settings image and
// edits the user's VoiceOver preference files. Its start request, keys and last-phrase reader need neither, so VoiceOver
// runs with the user's own settings.
import {execFile,spawn,type ChildProcess} from 'node:child_process';
import {existsSync} from 'node:fs';
import {mkdtemp,rm,writeFile} from 'node:fs/promises';
import path from 'node:path';
import {promisify} from 'node:util';
import {requestStart} from '@guidepup/guidepup/lib/macOS/VoiceOver/start.js';
import {waitForReady} from '@guidepup/guidepup/lib/macOS/VoiceOver/waitForReady.js';
import {isRunning} from '@guidepup/guidepup/lib/macOS/VoiceOver/isRunning.js';
import {terminateVoiceOverProcess} from '@guidepup/guidepup/lib/macOS/VoiceOver/terminateVoiceOverProcess.js';
import {lastSpokenPhrase} from '@guidepup/guidepup/lib/macOS/VoiceOver/lastSpokenPhrase.js';
import {keyCodeCommands} from '@guidepup/guidepup/lib/macOS/VoiceOver/keyCodeCommands.js';
import {sendKeys} from '@guidepup/guidepup/lib/macOS/sendKeys/sendKeys.js';
import {KeyCodes} from '@guidepup/guidepup/lib/macOS/KeyCodes.js';
import {Modifiers} from '@guidepup/guidepup/lib/macOS/Modifiers.js';
import {Listener,type KeyPhrase} from './phrases';

const run=promisify(execFile);
const script=async(source:string,...args:string[])=>(await run('/usr/bin/osascript',['-e',`on run argv\n${source}\nend run`,...args],{timeout:15000})).stdout.trim();
export const running=()=>isRunning(undefined,true);
export type BrowserName='safari'|'chrome';
type Command=keyof typeof keyCodeCommands;

export class Browser{
 readonly name:BrowserName;#pid=0;#chrome:ChildProcess|null=null;#profile='';#origin='';#ownSafari=false;
 constructor(name:BrowserName){this.name=name;}
 /** The page in a window of its own. Chrome gets an empty profile; Safari has no such option, so it is the user's Safari. */
 async open(url:string){
  this.#origin=new URL(url).origin+'/';
  if(this.name==='chrome'){
   const app='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';if(!existsSync(app))throw new Error('Google Chrome is not installed');
   this.#profile=await mkdtemp(path.join(path.dirname(process.env.MAPS_VOICEOVER_OFFLINE_FLAG!),'chrome-'));
   this.#chrome=spawn(app,[`--user-data-dir=${this.#profile}`,'--no-first-run','--no-default-browser-check','--use-mock-keychain','--new-window',url],{stdio:'ignore'});this.#pid=this.#chrome.pid!;
  }else{
   this.#ownSafari=!await this.#safari();
   await script('tell application "Safari"\nactivate\nmake new document with properties {URL:item 1 of argv}\nend tell',url);
   this.#pid=await this.#safari();
  }
  await this.front();
 }
 async #safari(){return Number((await run('/usr/bin/pgrep',['-x','Safari']).catch(()=>({stdout:''}))).stdout.split('\n')[0]);}
 async front(){
  for(let i=0;;i++)try{await script('tell application "System Events" to set frontmost of (first process whose unix id is (item 1 of argv as integer)) to true',String(this.#pid));return;}
  catch(e){if(i===20)throw new Error(`${this.name} did not come to the front`,{cause:e});await new Promise(r=>setTimeout(r,250));}
 }
 /** Keys go to whatever is in front, so never send one to another program. */
 async mustBeFront(){const pid=Number(await script('tell application "System Events" to return unix id of first process whose frontmost is true'));if(pid!==this.#pid)throw new Error(`Another program came to the front; no key was sent. Leave ${this.name} in front while this runs.`);}
 /** Closes only what open() opened: the user's other Safari windows and tabs stay. */
 async close(){
  if(this.#chrome){const gone=this.#chrome.exitCode===null&&this.#chrome.signalCode===null?new Promise(r=>this.#chrome!.once('exit',r)):null;this.#chrome.kill();await gone;await rm(this.#profile,{recursive:true,force:true,maxRetries:5,retryDelay:200});this.#chrome=null;}
  else if(this.#origin){await script('tell application "Safari"\nrepeat with w in (every window)\ntry\nclose (every tab of w whose URL starts with item 1 of argv)\nend try\nend repeat\nend tell',this.#origin);if(this.#ownSafari)await script('tell application "Safari" to quit');}
  this.#origin='';
 }
}

export class VoiceOver{
 readonly listener=new Listener(()=>lastSpokenPhrase());
 async start(){
  if(await running())throw new Error('VoiceOver is already running. Turn it off with Command-F5 first; nothing was started.');
  try{requestStart();await waitForReady();this.listener.start();}catch(e){await this.stop();throw e;}
 }
 async stop(){
  await this.listener.stop();await terminateVoiceOverProcess();
  if(await running())throw new Error('VoiceOver is still running. Turn it off with Command-F5.');
 }
}

/** One journey: keys to one browser, and the phrases that matter. */
export class Journey{
 readonly key:KeyPhrase[]=[];#mark=0;
 readonly voice:VoiceOver;readonly browser:Browser;
 constructor(voice:VoiceOver,browser:Browser){this.voice=voice;this.browser=browser;this.#mark=voice.listener.heard.length;}
 get position(){return this.voice.listener.heard.length;}
 async #send(keys:Parameters<typeof sendKeys>[0]){await this.browser.mustBeFront();this.#mark=this.position;try{await sendKeys(keys);}catch(e){throw new Error('macOS refused a key press: '+String((e as Error).cause??e),{cause:e});}}
 async press(name:Command){await this.#send(keyCodeCommands[name]);}
 async activate(){await this.press('performDefaultActionForItem');}
 async enter(){await this.#send({keyCode:KeyCodes.Enter});}
 /** Replaces the field's text. */
 async type(text:string){await this.#send({characters:'a',modifiers:[Modifiers.Command]});await this.#send({characters:text});}
 async hush(){await this.#send({keyCode:KeyCodes.Control});}
 /** Spoken since the last key. */
 async hears(step:string,pattern:RegExp,timeout=15000){const spoken=await this.voice.listener.expect(step,pattern,this.#mark,timeout);this.key.push({step,spoken});return spoken;}
 /** Repeats a VoiceOver move until what it reads matches. */
 async moveTo(step:string,command:Command,pattern:RegExp,limit=40){
  const read:string[]=[];
  for(let i=0;i<limit;i++){
   await this.press(command);
   for(const end=Date.now()+1500;Date.now()<end&&this.position===this.#mark;)await new Promise(r=>setTimeout(r,50));
   const spoken=this.voice.listener.heard.slice(this.#mark).map(h=>h.text),found=spoken.find(t=>pattern.test(t));if(found)return found;
   read.push(...spoken);
  }
  throw new Error(`${step}: ${limit} times ${command} never read ${pattern}. Heard: ${JSON.stringify(read)}`);
 }
 async focusIs(step:string,pattern:RegExp){await this.press('describeItemWithKeyboardFocus');return this.hears(step,pattern,5000);}
}

/** While on, the fixture drops every connection, which is what a page sees when the network is gone. */
export async function network(on:boolean){const flag=process.env.MAPS_VOICEOVER_OFFLINE_FLAG!;if(on)await rm(flag,{force:true});else await writeFile(flag,'');}
export async function versions(browser:BrowserName){
 const app=browser==='safari'?'/Applications/Safari.app':'/Applications/Google Chrome.app';
 return {macos:(await run('/usr/bin/sw_vers',['-productVersion'])).stdout.trim(),browser:(await run('/usr/bin/defaults',['read',app+'/Contents/Info','CFBundleShortVersionString'])).stdout.trim()};
}
