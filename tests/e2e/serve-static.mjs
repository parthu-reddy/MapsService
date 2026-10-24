import http from 'node:http';
import {readFile,stat,writeFile,rename} from 'node:fs/promises';
import {resolve,extname,sep} from 'node:path';
import {createHash} from 'node:crypto';
const [directory,readyFile,tileOrigin]=process.argv.slice(2),root=resolve(directory);
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.json':'application/json','.ttf':'font/ttf','.txt':'text/plain; charset=utf-8'};
const server=http.createServer(async(req,res)=>{
 try{
  if(req.method!=='GET' && req.method!=='HEAD'){res.writeHead(405);res.end();return;}
  let name=decodeURIComponent(new URL(req.url,'http://fixture.invalid').pathname);if(name==='/')name='/index.html';
  const file=resolve(root,'.'+name);if(!file.startsWith(root+sep)){res.writeHead(403);res.end();return;}
  if(!(await stat(file)).isFile()){res.writeHead(404);res.end();return;}
  let data=await readFile(file);
  if(tileOrigin && name==='/style.json'){
   const style=JSON.parse(data.toString());
   style.glyphs=tileOrigin+'/font/{fontstack}/{range}';
   style.sources.fixture.tiles=[tileOrigin+'/'+(style.metadata?.mapsservice_archive_id??'fixture')+'/{z}/{x}/{y}'];
   for(const key of Object.keys(style['font-faces']))style['font-faces'][key]=origin+new URL(style['font-faces'][key]).pathname;
   data=Buffer.from(JSON.stringify(style));
  }else if(tileOrigin && name==='/index.html')data=Buffer.from(data.toString().replace('http://127.0.0.1:8786',tileOrigin).replace('http://127.0.0.1:8789',tileOrigin));
  else if(tileOrigin && name==='/browser.js')data=Buffer.from(data.toString().replace("'http://127.0.0.1:8786'",JSON.stringify(tileOrigin)));
  res.writeHead(200,{'Content-Type':mime[extname(file)]??'application/octet-stream','Content-Length':data.length,'Cache-Control':'no-store','ETag':'"'+createHash('sha256').update(data).digest('hex')+'"'});res.end(req.method==='HEAD'?undefined:data);
 }catch{res.writeHead(404);res.end();}
});
let origin;
server.listen(0,'127.0.0.1',async()=>{origin='http://127.0.0.1:'+server.address().port;await writeFile(readyFile+'.tmp',JSON.stringify({origin,root,pid:process.pid}));await rename(readyFile+'.tmp',readyFile);});
for(const signal of ['SIGTERM','SIGINT'])process.on(signal,()=>server.close(()=>process.exit(0)));
