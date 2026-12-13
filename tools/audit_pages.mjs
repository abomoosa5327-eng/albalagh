import { spawn } from 'node:child_process';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
const ROOT='/home/sandbox/albalagh/dist';
const OUT=process.argv[2]||'/tmp/audit.jsonl';
const MIME={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.png':'image/png','.svg':'image/svg+xml','.woff2':'font/woff2','.woff':'font/woff','.ttf':'font/ttf','.json':'application/json','.webmanifest':'application/manifest+json','.ico':'image/x-icon'};
const server=http.createServer((req,res)=>{const u=decodeURIComponent(req.url.split('?')[0]);let f=path.join(ROOT,u);if(u.endsWith('/'))f=path.join(f,'index.html');fs.readFile(f,(e,b)=>{if(e){res.writeHead(404);res.end('nf');return;}res.writeHead(200,{'Content-Type':MIME[path.extname(f)]||'application/octet-stream'});res.end(b);});});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const base=`http://127.0.0.1:${server.address().port}`;
function walk(d,acc=[]){for(const f of fs.readdirSync(d)){const p=path.join(d,f);const st=fs.statSync(p);if(st.isDirectory())walk(p,acc);else if(f.endsWith('.html'))acc.push(p);}return acc;}
const pages=walk(ROOT).map(p=>p.replace(ROOT,''));
const port=9600+Math.floor(Math.random()*300);
const chrome=spawn('google-chrome',['--headless=new',`--remote-debugging-port=${port}`,'--no-sandbox','--disable-gpu','--disable-dev-shm-usage','about:blank'],{stdio:'ignore'});
let wsUrl; for(let i=0;i<120;i++){try{const r=await fetch(`http://127.0.0.1:${port}/json/version`);wsUrl=(await r.json()).webSocketDebuggerUrl;break;}catch(e){await new Promise(r=>setTimeout(r,100));}}
const ws=new WebSocket(wsUrl); await new Promise(r=>ws.addEventListener('open',r));
let idc=0; const pending=new Map(); let evts=[];
ws.addEventListener('message',e=>{const m=JSON.parse(e.data); if(m.id&&pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id);} else if(m.method) evts.push(m);});
const send=(method,params={},sid)=>{const id=++idc;const msg={id,method,params};if(sid)msg.sessionId=sid;ws.send(JSON.stringify(msg));return new Promise(r=>pending.set(id,r));};
const t=await send('Target.createTarget',{url:'about:blank'});
const at=await send('Target.attachToTarget',{targetId:t.result.targetId,flatten:true});
const sid=at.result.sessionId;
await send('Page.enable',{},sid); await send('Runtime.enable',{},sid); await send('Log.enable',{},sid); await send('Network.enable',{},sid);
const out=fs.openSync(OUT,'w');
for(const p of pages){
  evts=[];
  await send('Page.navigate',{url:base+p},sid);
  await new Promise(r=>setTimeout(r,700));
  const errs=[], failed=[], statuses=[];
  for(const e of evts){
    if(e.method==='Runtime.exceptionThrown') errs.push((e.params.exceptionDetails.exception&&e.params.exceptionDetails.exception.description||e.params.exceptionDetails.text||'').slice(0,200));
    if(e.method==='Runtime.consoleAPICalled' && e.params.type==='error') errs.push('console:'+e.params.args.map(a=>String(a.value||a.description||'')).join(' ').slice(0,200));
    if(e.method==='Log.entryAdded' && e.params.entry.level==='error') errs.push('log:'+String(e.params.entry.text).slice(0,200));
    if(e.method==='Network.loadingFailed') failed.push(String(e.params.errorText||''));
    if(e.method==='Network.responseReceived' && e.params.response.status>=400) statuses.push(e.params.response.status+' '+e.params.response.url.slice(-60));
  }
  const meta=await send('Runtime.evaluate',{expression:`JSON.stringify({title:document.title,lang:document.documentElement.lang,dir:document.documentElement.dir,imgs:document.images.length,noalt:[...document.images].filter(i=>!i.alt).length,links:[...document.querySelectorAll('a[href]')].length,scripts:document.scripts.length,h:document.body.scrollHeight})`,returnByValue:true},sid);
  const m=meta.result&&meta.result.result?JSON.parse(meta.result.result.value||'{}'):{};
  fs.writeSync(out, JSON.stringify({page:p, errs, failed, statuses, meta:m})+'\n');
}
fs.closeSync(out); chrome.kill(); server.close(); console.log('audited',pages.length,'pages');
