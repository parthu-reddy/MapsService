// Owned loopback edge fixture. Exact ranges are cached independently of the browser reader.
import http from 'node:http';
import {readFileSync,writeFileSync,renameSync,appendFileSync} from 'node:fs';
import {resolve,sep,extname} from 'node:path';
import {randomUUID} from 'node:crypto';
const config=JSON.parse(readFileSync(process.argv[2],'utf8')),root=resolve(config.directory),cache=new Map();
const counters={browser_ranges:0,browser_bytes:0,origin_reads:0,origin_bytes:0,edge_hits:0,credentials:0,failed:0};
const save=()=>{writeFileSync(config.counters+'.next',JSON.stringify(counters));renameSync(config.counters+'.next',config.counters);};
save();
const server=http.createServer(async(req,res)=>{
  const started=performance.now(),request_id=randomUUID();
  if(req.url==='/__clear_edge'&&req.method==='POST'){
    cache.clear();
    appendFileSync(config.audit,JSON.stringify({operation:'range_accounting',stage:'owned_edge_clear',request_id,duration_ms:performance.now()-started,error_kind:'none'})+'\n');
    res.writeHead(204);res.end();return;
  }
  if(req.url==='/archive'){
    const range=req.headers.range;
    if(req.method!=='GET'||typeof range!=='string'||!/^bytes=\d+-\d+$/.test(range)){res.writeHead(400);res.end();return;}
    counters.browser_ranges++;if(req.headers.authorization||req.headers.cookie)counters.credentials++;
    try{
      let value=cache.get(range);const hit=Boolean(value);
      if(hit)counters.edge_hits++;
      else{
        counters.origin_reads++;
        const response=await fetch(config.origin,{headers:{Range:range},signal:AbortSignal.timeout(4000),redirect:'error'});
        if(response.status!==206)throw Error('origin_range_refused');
        const body=Buffer.from(await response.arrayBuffer());
        if(body.length>65536||cache.size>=512||counters.origin_bytes+body.length>8*1024*1024)throw Error('edge_budget');
        value={body,contentRange:response.headers.get('content-range')};cache.set(range,value);counters.origin_bytes+=body.length;
      }
      counters.browser_bytes+=value.body.length;
      res.writeHead(206,{'Content-Type':'application/octet-stream','Content-Range':value.contentRange,'Content-Length':value.body.length,'Cache-Control':'no-store','X-Request-ID':request_id});res.end(value.body);
      appendFileSync(config.audit,JSON.stringify({operation:'range_accounting',stage:hit?'edge_hit':'origin_read',request_id,duration_ms:performance.now()-started,error_kind:'none',range,bytes:value.body.length})+'\n');
    }catch{
      counters.failed++;res.writeHead(503,{'X-Request-ID':request_id});res.end();
      appendFileSync(config.audit,JSON.stringify({operation:'range_accounting',stage:'range_read',request_id,duration_ms:performance.now()-started,error_kind:'dependency_or_budget'})+'\n');
    }finally{save();}
    return;
  }
  try{
    if(req.method!=='GET')throw Error('method');
    const pathname=new URL(req.url,'http://fixture.invalid').pathname;
    const path=resolve(root,pathname==='/'?'index.html':pathname.slice(1));
    if(!path.startsWith(root+sep))throw Error('path');
    const body=readFileSync(path);res.writeHead(200,{'Content-Type':({'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.json':'application/json'})[extname(path)]||'application/octet-stream','Cache-Control':'no-store'});res.end(body);
  }catch{res.writeHead(404);res.end();}
});
server.requestTimeout=6000;server.headersTimeout=5000;
await new Promise(r=>server.listen(config.port,'127.0.0.1',r));
writeFileSync(config.ready,JSON.stringify({url:`http://127.0.0.1:${config.port}/`}));
for(const signal of ['SIGINT','SIGTERM'])process.on(signal,()=>{server.closeAllConnections();server.close(()=>process.exit(0));});
