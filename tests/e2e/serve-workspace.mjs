// Owned HTTPS fixture ingress, with a separate client origin and explicit routes.
import https from 'node:https';
import http from 'node:http';
import {readFile,stat,writeFile} from 'node:fs/promises';
import {resolve,sep,extname} from 'node:path';
const [directory,configPath,readyFile,cert,key]=process.argv.slice(2);
const config=JSON.parse(await readFile(configPath,'utf8')),root=resolve(directory);
const replay=config.workflowReplay?JSON.parse(await readFile(config.workflowReplay,'utf8')).responses:null;
const tls={cert:await readFile(cert),key:await readFile(key)};
const maps=https.createServer(tls,(req,res)=>{
  const route=config.inspector&&req.url.startsWith('/inspector/')?config.inspector:req.url.startsWith('/maps/assets/')?config.assets:req.url.startsWith('/maps/public/')?config.tiles:null;
  if(!route){res.writeHead(404);res.end();return;}
  const target=http.request(route+req.url,{method:req.method,headers:{...req.headers,host:new URL(route).host}},up=>{res.writeHead(up.statusCode,up.headers);up.pipe(res);});
  target.setTimeout(10000,()=>target.destroy());target.on('error',()=>{res.writeHead(502);res.end();});req.pipe(target);
});
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.json':'application/json'};
const client=https.createServer(tls,async(req,res)=>{
  try{
    const pathname=new URL(req.url,'https://fixture.invalid').pathname;
    // The release coordinator uses the product's same-origin ingress contract.
    // Public asset CORS remains covered independently by the native map fixture.
    if(config.inspector&&pathname.startsWith('/inspector/')){
      const target=http.request(config.inspector+req.url,{method:req.method,headers:{...req.headers,host:new URL(config.inspector).host}},up=>{res.writeHead(up.statusCode,up.headers);up.pipe(res);});
      res.on('close',()=>{if(!res.writableEnded)target.destroy();});target.setTimeout(10000,()=>target.destroy());target.on('error',()=>{res.writeHead(502);res.end();});req.pipe(target);return;
    }
    if(config.terrain&&pathname.startsWith(config.base+'api/v1/terrain/')){
      const target=http.request(config.terrain+req.url,{method:req.method,headers:{...req.headers,host:new URL(config.terrain).host}},up=>{res.writeHead(up.statusCode,up.headers);up.pipe(res);});
      res.on('close',()=>{if(!res.writableEnded)target.destroy();});target.setTimeout(5000,()=>target.destroy());target.on('error',()=>{if(!res.headersSent)res.writeHead(502);res.end();});req.pipe(target);return;
    }
    if(pathname.startsWith(config.base+'api/')){
      if(replay&&req.method==='GET'){
       const u=new URL(req.url,'https://fixture.invalid'),q=u.searchParams;let k='/'+pathname.slice(config.base.length);
       if(k==='/api/v1/search')k+='?q='+encodeURIComponent(q.get('q')??'');
       else if(k.endsWith('/neighbors'))k+='?include_corners='+(q.get('include_corners')??'false');
       if(replay[k]){res.writeHead(replay[k].status,{'Content-Type':'application/json','Cache-Control':'no-store'});res.end(JSON.stringify(replay[k].body));return;}
      }
      const upstream=config.area&&(pathname.startsWith(config.base+'api/v1/auth/')||pathname.startsWith(config.base+'api/v1/road-metadata/')||pathname.startsWith(config.base+'api/v1/roads/')||pathname.startsWith(config.base+'api/v1/area-editor/')||pathname.startsWith(config.base+'api/v1/areas')||pathname===config.base+'api/v1/search/resources'||pathname.startsWith(config.base+'api/v1/resources')||pathname.startsWith(config.base+'api/v1/metadata/')||pathname.startsWith(config.base+'api/v1/inspection/')||pathname.startsWith(config.base+'api/v1/saved-routes/')||pathname===config.base+'api/fixture-workflow'||pathname===config.base+'api/fixture-status')?config.area:config.postal&&pathname.startsWith(config.base+'api/v1/countries/IN/postal-codes/')?config.postal:config.edge;
      const target=http.request(upstream+(pathname===config.base+'api/fixture-status'?'/fixture-status':'/'+req.url.slice(config.base.length)),{method:req.method,headers:{...req.headers,host:new URL(upstream).host}},up=>{res.writeHead(up.statusCode,up.headers);up.pipe(res);});
      res.on('close',()=>{if(!res.writableEnded)target.destroy();});target.setTimeout(5000,()=>target.destroy());target.on('error',()=>{res.writeHead(502);res.end();});req.pipe(target);return;
    }
    if(req.method!=='GET'&&req.method!=='HEAD'){res.writeHead(405);res.end();return;}
    let path=new URL(req.url,'https://fixture.invalid').pathname;
    if(!path.startsWith(config.base)){res.writeHead(404);res.end();return;}
    path=path.slice(config.base.length)||'index.html';
    const file=resolve(root,path);
    if(!file.startsWith(root+sep)||!(await stat(file)).isFile()){res.writeHead(404);res.end();return;}
    const b=await readFile(file);res.writeHead(200,{'Content-Type':mime[extname(file)]??'application/octet-stream','Content-Length':b.length,'Cache-Control':'no-store'});res.end(req.method==='HEAD'?undefined:b);
  }catch{res.writeHead(404);res.end();}
});
await Promise.all([new Promise(r=>maps.listen(config.mapsPort,'127.0.0.1',r)),new Promise(r=>client.listen(config.clientPort,'127.0.0.1',r))]);
await writeFile(readyFile,JSON.stringify({maps:'https://localhost:'+config.mapsPort,client:'https://localhost:'+config.clientPort+config.base}));
for(const signal of ['SIGTERM','SIGINT'])process.on(signal,()=>{maps.close();client.close(()=>process.exit(0));});
