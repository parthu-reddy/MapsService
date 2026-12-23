// Owned HTTPS fixture ingress, with a separate client origin and explicit routes. With `voiceover` it is plain HTTP on
// localhost, because the real Safari refuses a self-signed certificate; it then also answers the recorded directions
// request and, while the offline flag file exists, drops every client connection.
import https from 'node:https';
import http from 'node:http';
import {readFile,stat,writeFile} from 'node:fs/promises';
import {existsSync} from 'node:fs';
import {isDeepStrictEqual} from 'node:util';
import {resolve,sep,extname,dirname} from 'node:path';
import {createHash} from 'node:crypto';
const [directory,configPath,readyFile,cert,key]=process.argv.slice(2);
const config=JSON.parse(await readFile(configPath,'utf8')),root=resolve(directory);
const replay=config.workflowReplay?JSON.parse(await readFile(config.workflowReplay,'utf8')).responses:null;
// The retained replay is served as the national release set the client attaches (api/v1/release/): bootstrap, context,
// one pinned set with graph/search/postal/tiles services. The bootstrap document carries the context, the route
// capabilities, the search options, the notices and the features. Search,
// postal and route-capability bodies are the retained native captures, unchanged; only their addresses are the set's.
// The retained route-capabilities bytes belong to an older engine run. The saved-route fixture is the current engine's
// output, and its request rows carry the identities the engine accepts, so the served capabilities take those three.
const engineRows=config.workflowReplay?JSON.parse(await readFile(resolve(dirname(config.workflowReplay),'../savedroutes/native-directions.json'),'utf8')):null;
const engineIdentity=engineRows?.find(r=>r.status===200&&r.request?.graph_release)?.request;
const releaseId=config.workflowReplay?createHash('sha256').update(await readFile(config.workflowReplay)).digest('hex'):null;
function nationalRelease(pathname,query,send){
  const base=config.base+'api/v1/release/',set=base+'v1/sets/'+releaseId+'/';
  const json=(status,body,headers={})=>send(status,body,headers);
  const context=()=>({contract:1,release:releaseId,expires_at_utc:new Date(Date.now()+3600000).toISOString(),synthetic:true,services:{graph:set+'graph/',tiles:set+'tiles/',search:set+'search/',postal:set+'postal/'}});
  const recorded=replay['/api/v1/routes/capabilities'];
  const {graph_release,coverage_snapshot,profile_gate}=engineIdentity??recorded.body,capabilities={...recorded.body,graph_release,coverage_snapshot,profile_gate};
  const feature=available=>({available,reason:available?'RELEASE_ACTIVE':'DATA_RELEASE_UNAVAILABLE'});
  if(pathname===base+'bootstrap')return json(200,{version:1,base,context:context(),route_capabilities:capabilities,
    search_options:{version:1,production_admitted:false,scope:'regional_development',postal_boundaries:'selected_original_source_development'},
    attribution:{version:1,notices:[{services:['graph','search','postal'],text:'Synthetic retained fixture data; not a production map release.',source_sha256:releaseId}]},
    assets:null,features:{map:feature(true),postal:feature(true),routing:feature(true),editing:feature(false),search:feature(true),terrain:feature(false)},suggest:feature(false)});
  if(pathname===base+'v1/context')return json(200,context());
  if(!pathname.startsWith(set))return null;
  const rest=pathname.slice(set.length),setHeaders={'X-Maps-Release':releaseId,'X-Maps-Contract':'1'};
  let key=null;
  if(rest==='graph/capabilities')key='/api/v1/routes/capabilities';
  else if(rest==='search/search')key='/api/v1/search?q='+encodeURIComponent(query.get('q')??'');
  else if(rest.startsWith('search/features/'))key='/api/v1/features/'+rest.slice('search/features/'.length);
  else if(rest.startsWith('postal/')){key='/api/v1/countries/IN/postal-codes/'+rest.slice('postal/'.length);if(key.endsWith('/neighbors'))key+='?include_corners='+(query.get('include_corners')??'false');}
  if(key==='/api/v1/routes/capabilities')return json(recorded.status,capabilities,setHeaders);
  if(key&&replay[key])return json(replay[key].status,replay[key].body,setHeaders);
  return json(404,{error:{code:'NOT_FOUND'}},setHeaders);
}
const scheme=config.voiceover?'http':'https',tls=config.voiceover?null:{cert:await readFile(cert),key:await readFile(key)};
const serve=handler=>tls?https.createServer(tls,handler):http.createServer(handler);
const directions=config.voiceover?engineRows.find(r=>r.status===200&&r.request.profile==='car'&&r.request.locations.length===2):null;
const maps=serve((req,res)=>{
  const route=config.inspector&&req.url.startsWith('/inspector/')?config.inspector:req.url.startsWith('/maps/assets/')?config.assets:req.url.startsWith('/maps/public/')?config.tiles:null;
  if(!route){res.writeHead(404);res.end();return;}
  const target=http.request(route+req.url,{agent:false,method:req.method,headers:{...req.headers,host:new URL(route).host}},up=>{res.writeHead(up.statusCode,up.headers);up.pipe(res);});
  target.setTimeout(10000,()=>target.destroy());target.on('error',e=>{console.error(JSON.stringify({operation:'ingress_proxy',stage:'upstream',cause:e.code??'error',path:req.url.split('?')[0]}));res.writeHead(502);res.end();});req.pipe(target);
});
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.json':'application/json'};
// Two client origins over one handler: the national origin attaches the release set (search, PIN lookup, directions);
// the private origin does not, so the saved-route, relations and analysis panels the client hides in national mode render.
const handleClient=national=>async(req,res)=>{
  if(config.voiceover&&existsSync(config.voiceover.offlineFlag)){req.socket.destroy();return;}
  try{
    const pathname=new URL(req.url,'https://fixture.invalid').pathname;
    // The release coordinator uses the product's same-origin ingress contract.
    // Public asset CORS remains covered independently by the native map fixture.
    if(config.inspector&&pathname.startsWith('/inspector/')){
      const target=http.request(config.inspector+req.url,{agent:false,method:req.method,headers:{...req.headers,host:new URL(config.inspector).host}},up=>{res.writeHead(up.statusCode,up.headers);up.pipe(res);});
      res.on('close',()=>{if(!res.writableEnded)target.destroy();});target.setTimeout(10000,()=>target.destroy());target.on('error',e=>{console.error(JSON.stringify({operation:'ingress_proxy',stage:'upstream',cause:e.code??'error',path:req.url.split('?')[0]}));res.writeHead(502);res.end();});req.pipe(target);return;
    }
    if(config.terrain&&pathname.startsWith(config.base+'api/v1/terrain/')){
      const target=http.request(config.terrain+req.url,{agent:false,method:req.method,headers:{...req.headers,host:new URL(config.terrain).host}},up=>{res.writeHead(up.statusCode,up.headers);up.pipe(res);});
      res.on('close',()=>{if(!res.writableEnded)target.destroy();});target.setTimeout(5000,()=>target.destroy());target.on('error',e=>{console.error(JSON.stringify({operation:'ingress_proxy',stage:'upstream',cause:e.code??'error',path:req.url.split('?')[0]}));if(!res.headersSent)res.writeHead(502);res.end();});req.pipe(target);return;
    }
    if(directions&&national&&req.method==='POST'&&pathname===config.base+'api/v1/release/v1/sets/'+releaseId+'/graph/directions'){
      const chunks=[];for await(const chunk of req)chunks.push(chunk);
      const known=isDeepStrictEqual(JSON.parse(Buffer.concat(chunks).toString()),{...directions.request,exclude_ferries:false});
      res.writeHead(known?200:422,{'Content-Type':'application/json','Cache-Control':'no-store','X-Maps-Release':releaseId,'X-Maps-Contract':'1'});res.end(JSON.stringify(known?directions.body:{error:{code:'NOT_RECORDED'}}));return;
    }
    if(national&&replay&&req.method==='GET'&&pathname.startsWith(config.base+'api/v1/release/')){
      const u=new URL(req.url,'https://fixture.invalid');
      const handled=nationalRelease(pathname,u.searchParams,(status,body,headers)=>{res.writeHead(status,{'Content-Type':'application/json','Cache-Control':'no-store',...headers});res.end(JSON.stringify(body));return true;});
      if(handled)return;
    }
    if(pathname.startsWith(config.base+'api/')){
      // The search service answers a PIN with the postal directory's own entry (internal/discovery/handler.go), so the
      // postal fixture does too: the entry and its refusals are the postal service's.
      const code=/^\d{6}$/.exec(new URL(req.url,'https://fixture.invalid').searchParams.get('q')??'')?.[0];
      if(config.postal&&!replay&&code&&req.method==='GET'&&pathname===config.base+'api/v1/search'){
       const found=await fetch(config.postal+'/api/v1/countries/IN/postal-codes/'+code),body=await found.json();
       res.writeHead(found.status,{'Content-Type':'application/json','Cache-Control':'no-store'});res.end(JSON.stringify(found.ok?{kind:'pin',postal:body}:body));return;
      }
      if(replay&&req.method==='GET'){
       const u=new URL(req.url,'https://fixture.invalid'),q=u.searchParams;let k='/'+pathname.slice(config.base.length);
       if(k==='/api/v1/search')k+='?q='+encodeURIComponent(q.get('q')??'');
       else if(k.endsWith('/neighbors'))k+='?include_corners='+(q.get('include_corners')??'false');
       if(replay[k]){res.writeHead(replay[k].status,{'Content-Type':'application/json','Cache-Control':'no-store'});res.end(JSON.stringify(replay[k].body));return;}
      }
      const upstream=config.area&&(pathname.startsWith(config.base+'api/v1/auth/')||pathname.startsWith(config.base+'api/v1/road-metadata/')||pathname.startsWith(config.base+'api/v1/roads/')||pathname.startsWith(config.base+'api/v1/area-editor/')||pathname.startsWith(config.base+'api/v1/areas')||pathname===config.base+'api/v1/search/resources'||pathname.startsWith(config.base+'api/v1/resources')||pathname.startsWith(config.base+'api/v1/metadata/')||pathname.startsWith(config.base+'api/v1/inspection/')||pathname.startsWith(config.base+'api/v1/saved-routes/')||pathname===config.base+'api/fixture-workflow'||pathname===config.base+'api/fixture-status')?config.area:config.postal&&pathname.startsWith(config.base+'api/v1/countries/IN/postal-codes/')?config.postal:config.edge;
      const target=http.request(upstream+(pathname===config.base+'api/fixture-status'?'/fixture-status':'/'+req.url.slice(config.base.length)),{agent:false,method:req.method,headers:{...req.headers,host:new URL(upstream).host}},up=>{res.writeHead(up.statusCode,up.headers);up.pipe(res);});
      res.on('close',()=>{if(!res.writableEnded)target.destroy();});target.setTimeout(5000,()=>target.destroy());target.on('error',e=>{console.error(JSON.stringify({operation:'ingress_proxy',stage:'upstream',cause:e.code??'error',path:req.url.split('?')[0]}));res.writeHead(502);res.end();});req.pipe(target);return;
    }
    if(req.method!=='GET'&&req.method!=='HEAD'){res.writeHead(405);res.end();return;}
    let path=new URL(req.url,'https://fixture.invalid').pathname;
    if(!path.startsWith(config.base)){res.writeHead(404);res.end();return;}
    path=path.slice(config.base.length)||'index.html';
    const file=resolve(root,path);
    if(!file.startsWith(root+sep)||!(await stat(file)).isFile()){res.writeHead(404);res.end();return;}
    const b=await readFile(file);res.writeHead(200,{'Content-Type':mime[extname(file)]??'application/octet-stream','Content-Length':b.length,'Cache-Control':'no-store'});res.end(req.method==='HEAD'?undefined:b);
  }catch{res.writeHead(404);res.end();}
};
const client=serve(handleClient(true)),privateClient=config.privateClientPort?serve(handleClient(false)):null;
await Promise.all([new Promise(r=>maps.listen(config.mapsPort,'127.0.0.1',r)),new Promise(r=>client.listen(config.clientPort,'127.0.0.1',r)),...(privateClient?[new Promise(r=>privateClient.listen(config.privateClientPort,'127.0.0.1',r))]:[])]);
await writeFile(readyFile,JSON.stringify({maps:scheme+'://localhost:'+config.mapsPort,client:scheme+'://localhost:'+config.clientPort+config.base,...(privateClient?{privateClient:scheme+'://localhost:'+config.privateClientPort+config.base}:{})}));
for(const signal of ['SIGTERM','SIGINT'])process.on(signal,()=>{maps.close();privateClient?.close();client.close(()=>process.exit(0));});
