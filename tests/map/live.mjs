// A page for React to draw into, so that a test can press, type and wait as a visitor does: only the parts of a document that
// React and the shared components use. It measures and styles nothing; how a screen looks is checked in pictures.
class Style{setProperty(k,v){this[k]=v;}removeProperty(k){delete this[k];}getPropertyValue(k){return this[k]??'';}}
class Target{
 #heard=[];
 addEventListener(type,run,options){const capture=options===true||!!options?.capture;if(run&&!this.#heard.some(h=>h.type===type&&h.run===run&&h.capture===capture))this.#heard.push({type,run,capture,once:!!options?.once});}
 removeEventListener(type,run,options){const capture=options===true||!!options?.capture;this.#heard=this.#heard.filter(h=>!(h.type===type&&h.run===run&&h.capture===capture));}
 hear(event,capture){for(const h of [...this.#heard])if(h.type===event.type&&(capture===undefined||h.capture===capture)){if(h.once)this.#heard=this.#heard.filter(x=>x!==h);event.currentTarget=this;(h.run.handleEvent??h.run).call(h.run.handleEvent?h.run:this,event);}}
 dispatchEvent(event){
  Object.defineProperty(event,'target',{value:this,configurable:true});Object.defineProperty(event,'currentTarget',{value:null,writable:true,configurable:true});
  const path=[];for(let at=this;at;at=at.parentNode??(at===document?window:null))path.push(at);
  let ended=false;const stop=event.stopPropagation;event.stopPropagation=()=>{ended=true;stop?.call(event);};
  for(const at of path.toReversed()){if(!ended)at.hear(event,true);}
  for(const at of path){if(!ended&&(event.bubbles||at===this))at.hear(event,false);}
  return !event.defaultPrevented;
 }
}
class Node_ extends Target{
 childNodes=[];parentNode=null;
 constructor(type,name){super();this.nodeType=type;this.nodeName=name;this.ownerDocument=globalThis.document;}
 get firstChild(){return this.childNodes[0]??null;}get lastChild(){return this.childNodes.at(-1)??null;}
 get nextSibling(){const all=this.parentNode?.childNodes;return all?.[all.indexOf(this)+1]??null;}
 get parentElement(){return this.parentNode?.nodeType===1?this.parentNode:null;}
 get isConnected(){for(let at=this;at;at=at.parentNode)if(at===document)return true;return false;}
 insertBefore(node,before){node.remove();const at=before?this.childNodes.indexOf(before):this.childNodes.length;if(at<0)throw Error('not a child');this.childNodes.splice(at,0,node);node.parentNode=this;return node;}
 appendChild(node){return this.insertBefore(node,null);}
 removeChild(node){const at=this.childNodes.indexOf(node);if(at<0)throw Error('not a child');this.childNodes.splice(at,1);node.parentNode=null;if(document.activeElement&&!document.activeElement.isConnected)document.activeElement=document.body;return node;}
 remove(){this.parentNode?.removeChild(this);}
 contains(node){for(let at=node;at;at=at.parentNode)if(at===this)return true;return false;}
 get textContent(){return this.nodeType===3?this.nodeValue:this.childNodes.map(n=>n.textContent).join('');}
 set textContent(text){for(const n of [...this.childNodes])n.remove();if(text)this.appendChild(document.createTextNode(text));}
}
/** `tag`, `[name]` and `[name="value"]` in any mix, with `:not()`, and lists of these. */
const fits=(el,selector)=>selector.split(/,(?![^(]*\))/).some(one=>{
 const [,tag,rest]=/^\s*([\w-]*)(.*?)\s*$/.exec(one);
 return (!tag||el.localName===tag)&&[...rest.matchAll(/:not\(([^)]*)\)|\[([\w-]+)(?:="?([^\]"]*)"?)?\]|([.#])([\w-]+)/g)].every(([,not,name,value,mark,word])=>
  not?!fits(el,not):name?el.hasAttribute(name)&&(value===undefined||el.getAttribute(name)===value):mark==='#'?el.id===word:(el.getAttribute('class')??'').split(' ').includes(word));});
class Element_ extends Node_{
 attributes=new Map();style=new Style();#value='';#checked=false;scrollTop=0;scrollHeight=0;clientHeight=0;offsetWidth=0;offsetHeight=0;
 constructor(name,space){super(1,space?name:name.toUpperCase());this.localName=name;this.tagName=this.nodeName;this.namespaceURI=space??'http://www.w3.org/1999/xhtml';this.type=name==='button'?'submit':'text';}
 setAttribute(k,v){this.attributes.set(k,String(v));if(k==='type')this.type=v;}getAttribute(k){return this.attributes.get(k)??null;}hasAttribute(k){return this.attributes.has(k);}removeAttribute(k){this.attributes.delete(k);}
 get id(){return this.getAttribute('id')??'';}get hidden(){return this.hasAttribute('hidden');}
 get value(){return this.localName==='select'?this.#value||this.querySelectorAll('option')[0]?.value||'':this.localName==='option'&&this.hasAttribute('value')?this.getAttribute('value'):this.#value;}set value(v){this.#value=String(v);}
 get checked(){return this.#checked;}set checked(on){this.#checked=on;if(on&&this.type==='radio')for(const other of document.querySelectorAll('input[name="'+this.name+'"]'))if(other!==this)other.checked=false;}
 get name(){return this.getAttribute('name')??'';}set name(v){this.setAttribute('name',v);}
 get options(){return this.querySelectorAll('option');}get disabled(){return this.hasAttribute('disabled');}
 get form(){const id=this.getAttribute('form');return id?document.querySelectorAll('form').find(f=>f.id===id):this.closest('form');}
 get children(){return this.childNodes.filter(n=>n.nodeType===1);}
 querySelectorAll(selector){return this.childNodes.flatMap(n=>n.nodeType===1?[...fits(n,selector)?[n]:[],...n.querySelectorAll(selector)]:[]);}
 querySelector(selector){return this.querySelectorAll(selector)[0]??null;}
 matches(selector){return fits(this,selector);}closest(selector){for(let at=this;at?.nodeType===1;at=at.parentNode)if(fits(at,selector))return at;return null;}
 focus(){if(document.activeElement===this)return;document.activeElement=this;this.dispatchEvent(new Event('focusin',{bubbles:true}));}blur(){document.activeElement=document.body;}
 getBoundingClientRect(){return {top:0,left:0,right:0,bottom:0,width:0,height:0,x:0,y:0};}getClientRects(){return [{}];}
 checkVisibility(){for(let at=this;at?.nodeType===1;at=at.parentNode)if(at.hidden)return false;return true;}
 scrollTo(){}scrollIntoView(){}animate(){return {finished:Promise.resolve(),cancel(){}};}
 click(){press(this);}
}
// React writes a field's value past its own watch on the property, which it finds on the class of the element.
class Input_ extends Element_{get value(){return super.value;}set value(v){super.value=v;}get checked(){return super.checked;}set checked(v){super.checked=v;}}
class Document_ extends Node_{
 oninput=null;
 constructor(){super(9,'#document');this.activeElement=null;this.visibilityState='visible';}
 createElement(name){return ['input','textarea','select'].includes(name)?new Input_(name):new Element_(name);}createElementNS(space,name){return new Element_(name,space);}
 createTextNode(text){const node=new Node_(3,'#text');node.nodeValue=text;return node;}createComment(text){const node=new Node_(8,'#comment');node.nodeValue=text;return node;}
 get defaultView(){return window;}
 querySelectorAll(s){return this.documentElement.querySelectorAll(s);}querySelector(s){return this.querySelectorAll(s)[0]??null;}getElementById(id){return this.querySelectorAll('[id]').find(e=>e.id===id)??null;}
}
const kept=()=>{const all=new Map();return new Proxy({getItem:k=>all.get(k)??null,setItem:(k,v)=>void all.set(k,String(v)),removeItem:k=>void all.delete(k),clear:()=>all.clear()},{ownKeys:()=>[...all.keys()],getOwnPropertyDescriptor:(_,k)=>all.has(k)?{enumerable:true,configurable:true,value:all.get(k)}:undefined});};
const window=Object.assign(new Target(),{Element:Element_,HTMLElement:Element_,SVGElement:class{},HTMLIFrameElement:class{},HTMLInputElement:Input_,Node:Node_,innerHeight:800,innerWidth:400,matchMedia:()=>({matches:false,addEventListener(){},removeEventListener(){}}),getComputedStyle:()=>new Style(),
 requestAnimationFrame:run=>setTimeout(()=>run(performance.now()),0),cancelAnimationFrame:clearTimeout,location:{pathname:'/',search:'',href:'http://maps.test/',origin:'http://maps.test',assign(){},reload(){}},sessionStorage:kept(),localStorage:kept(),scrollTo(){}});
class Watcher{observe(){}unobserve(){}disconnect(){}}
export const document=globalThis.document=window.document=new Document_();document.ownerDocument=null;
document.documentElement=new Element_('html');document.head=new Element_('head');document.body=new Element_('body');document.appendChild(document.documentElement);document.documentElement.appendChild(document.head);document.documentElement.appendChild(document.body);document.activeElement=document.body;
window.window=window.self=window;
for(const key of ['window','self','Element','HTMLElement','SVGElement','HTMLIFrameElement','HTMLInputElement','Node','matchMedia','getComputedStyle','requestAnimationFrame','cancelAnimationFrame','location','sessionStorage','localStorage'])Object.defineProperty(globalThis,key,{value:key==='window'||key==='self'?window:window[key],writable:true,configurable:true});
Object.assign(globalThis,{ResizeObserver:Watcher,IntersectionObserver:Watcher,MutationObserver:Watcher,IS_REACT_ACT_ENVIRONMENT:true});Object.assign(window,{ResizeObserver:Watcher,IntersectionObserver:Watcher,MutationObserver:Watcher});

const {component,require}=await import('./compile.mjs');
const {act,createElement}=require('react'),{createRoot}=require('react-dom/client');
export {act,component,createElement};
/** Lets every answer that is ready arrive and be drawn. */
export const settle=()=>act(async()=>{for(let i=0;i<12;i++)await new Promise(setImmediate);});
export async function mount(Component,props){
 const box=document.body.appendChild(document.createElement('div')),root=createRoot(box);
 const draw=async next=>{await act(async()=>root.render(createElement(Component,next)));await settle();};
 await draw(props);
 return {box,draw,end:async()=>{await act(async()=>root.unmount());box.remove();}};
}
const seen=el=>el.checkVisibility();
export const said=el=>el.textContent.replace(/\s+/g,' ').trim();
/** What the visitor can see on the page now. */
export const words=(box=document.body)=>{const read=n=>n.nodeType===3?n.nodeValue:n.hidden?'':n.childNodes.map(read).join(n.localName&&['span','b','small','strong'].includes(n.localName)?'':' ');return read(box).replace(/\s+/g,' ').trim();};
const named=el=>el.getAttribute('aria-label')??said(el);
const all=(tags,name,box=document.body)=>box.querySelectorAll(tags).filter(el=>seen(el)&&(typeof name==='string'?named(el)===name:name.test(named(el))));
export const buttons=(name=/./,box)=>all('button,a',name,box);
export const button=(name,box)=>{const found=buttons(name,box);if(found.length!==1)throw Error(`${found.length} buttons "${name}" in: ${buttons(/./,box).map(named).join(' | ')}`);return found[0];};
export const field=name=>{for(const label of all('label',name)){const id=label.getAttribute('for');return id?document.getElementById(id):label.querySelector('input,textarea,select');}const own=all('input,textarea,select',name)[0];if(own)return own;throw Error('no field '+name+' in: '+all('label',/./).map(said).join(' | '));};
// React watches the property of each field and passes over a change that it saw being made, so a visitor's goes past the watch.
const write=(el,name,to)=>Object.getOwnPropertyDescriptor(Input_.prototype,name).set.call(el,to);
const send=(el,type,more={})=>act(async()=>{el.dispatchEvent(Object.assign(new Event(type,{bubbles:true,cancelable:true}),more));});
/** As a finger or a key would. A disabled control answers nothing. */
export async function press(el){
 if(el.disabled||el.closest('fieldset[disabled]'))return;
 if(!seen(el))throw Error('nobody can press what is hidden: '+named(el));
 el.focus();
 if(el.type==='checkbox'||el.type==='radio')write(el,'checked',el.type==='radio'||!el.checked);
 await send(el,'click',{button:0});
 if(el.localName==='button'&&el.type==='submit'&&el.form)await send(el.form,'submit');
 await settle();
}
/** Two quick taps, the second before anything was drawn after the first. */
export async function pressTwice(el){
 const event=()=>Object.assign(new Event(el.type==='submit'&&el.form?'submit':'click',{bubbles:true,cancelable:true}),{button:0}),to=el.type==='submit'&&el.form?el.form:el;
 await act(async()=>{to.dispatchEvent(event());to.dispatchEvent(event());});await settle();
}
export async function type(el,text){write(el,'value',text);await send(el,'input');await settle();}
export async function choose(el,value){write(el,'value',value);await send(el,'change');await settle();}
