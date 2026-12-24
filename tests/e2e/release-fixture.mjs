// The page offers search, PIN lookup and directions through the release its startup document pins. An owned fixture whose
// services are live answers under those addresses here: each request goes to the service and its answer comes back
// unchanged, with the pin's two headers.
import http from 'node:http';
import {createHash} from 'node:crypto';
const release=createHash('sha256').update('owned live fixture release').digest('hex');
const feature=available=>({available,reason:available?'RELEASE_ACTIVE':'DATA_RELEASE_UNAVAILABLE'});
// What the page is told where the fixture has no routing engine.
const NO_ROUTING={production_admitted:false,eta_model:'static_model',live_traffic:false,departure_time:false,ferry_exclusion:false,modes:[]};

/** services: {search,postal,routing}, the origins that exist. Returns true when the request was the release's. */
export async function liveRelease({base,services},req,res){
 const root=base+'api/v1/release/',set=root+'v1/sets/'+release+'/',url=new URL(req.url,'https://fixture.invalid');
 if(!url.pathname.startsWith(root))return false;
 const send=(status,body)=>{res.writeHead(status,{'Content-Type':'application/json','Cache-Control':'no-store'});res.end(JSON.stringify(body));return true;};
 const context={contract:1,release,expires_at_utc:new Date(Date.now()+3600000).toISOString(),synthetic:true,services:{graph:set+'graph/',tiles:set+'tiles/',search:set+'search/',postal:set+'postal/'}};
 if(url.pathname===root+'v1/context')return send(200,context);
 if(url.pathname===root+'bootstrap'){
  let capabilities=NO_ROUTING;
  if(services.routing){
   const asked=await fetch(services.routing+'/api/v1/routes/capabilities').catch(()=>null);
   // As the release service does (internal/releasebootstrap): an engine that cannot answer refuses the document.
   if(!asked?.ok)return send(503,{code:'RELEASE_UNAVAILABLE',remedy:'Reload the map to select a current compatible release.'});
   capabilities=await asked.json();
  }
  return send(200,{version:1,base:root,context,route_capabilities:capabilities,search_options:null,attribution:null,assets:null,
   features:{map:feature(true),postal:feature(!!services.postal),routing:feature(!!services.routing),editing:feature(false),search:feature(true),terrain:feature(false)},suggest:feature(false)});
 }
 if(!url.pathname.startsWith(set))return send(404,{error:{code:'NOT_FOUND'}});
 const [service,...parts]=url.pathname.slice(set.length).split('/'),rest=parts.join('/');
 const pinned={'X-Maps-Release':release,'X-Maps-Contract':'1'};
 // The search service answers a PIN with the postal directory's own entry (internal/discovery/handler.go), so where the
 // fixture has only the postal service, a PIN search does too: the entry and its refusals are the postal service's.
 const code=/^\d{6}$/.exec(url.searchParams.get('q')??'')?.[0];
 if(service==='search'&&rest==='search'&&!services.search&&services.postal&&code){
  const found=await fetch(services.postal+'/api/v1/countries/IN/postal-codes/'+code),body=await found.json();
  res.writeHead(found.status,{'Content-Type':'application/json','Cache-Control':'no-store',...pinned});res.end(JSON.stringify(found.ok?{kind:'pin',postal:body}:body));return true;
 }
 const [origin,path]=service==='graph'?[services.routing,'/api/v1/routes/']:service==='postal'?[services.postal,'/api/v1/countries/IN/postal-codes/']:service==='search'?[services.search,'/api/v1/']:[];
 if(!origin){res.writeHead(404,{'Content-Type':'application/json',...pinned});res.end('{"error":{"code":"NOT_FOUND"}}');return true;}
 const target=http.request(origin+path+rest+url.search,{agent:false,method:req.method,headers:{...req.headers,host:new URL(origin).host}},up=>{res.writeHead(up.statusCode,{...up.headers,...pinned});up.pipe(res);});
 res.on('close',()=>{if(!res.writableEnded)target.destroy();});target.setTimeout(10000,()=>target.destroy());
 target.on('error',e=>{console.error(JSON.stringify({operation:'release_fixture',stage:'upstream',cause:e.code??'error',service}));if(!res.headersSent)res.writeHead(502);res.end();});req.pipe(target);
 return true;
}
