import { spawn } from 'node:child_process'; import fs from 'node:fs'; import http from 'node:http'; import path from 'node:path';
const ROOT='/home/sandbox/albalagh/dist';
const MIME={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.png':'image/png','.svg':'image/svg+xml','.woff2':'font/woff2','.woff':'font/woff','.ttf':'font/ttf','.json':'application/json','.webmanifest':'application/manifest+json'};
const server=http.createServer((req,res)=>{const u=decodeURIComponent(req.url.split('?')[0]);let f=path.join(ROOT,u);if(u.endsWith('/'))f=path.join(f,'index.html');fs.readFile(f,(e,b)=>{if(e){res.writeHead(404);res.end('nf');return;}res.writeHead(200,{'Content-Type':MIME[path.extname(f)]||'application/octet-stream'});res.end(b);});});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const base=`http://127.0.0.1:${server.address().port}`;
const pages=['/index.html','/book/risala-wahida/index.html','/book/risala-wahida/1/index.html','/book/islam-brief/1/index.html','/book/khalq-wa-ghaya/3/index.html'];
const widths=[320,375,414,768,1024,1440];
const port=9700+Math.floor(Math.random()*200);
const chrome=spawn('google-chrome',['--headless=new',`--remote-debugging-port=${port}`,'--no-sandbox','--disable-gpu','--disable-dev-shm-usage','about:blank'],{stdio:'ignore'});
let wsUrl; for(let i=0;i<120;i++){try{const r=await fetch(`http://127.0.0.1:${port}/json/version`);wsUrl=(await r.json()).webSocketDebuggerUrl;break;}catch(e){await new Promise(r=>setTimeout(r,100));}}
const ws=new WebSocket(wsUrl); await new Promise(r=>ws.addEventListener('open',r));
let idc=0; const pending=new Map();
ws.addEventListener('message',e=>{const m=JSON.parse(e.data); if(m.id&&pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id);}});
const send=(method,params={},sid)=>{const id=++idc;const msg={id,method,params};if(sid)msg.sessionId=sid;ws.send(JSON.stringify(msg));return new Promise(r=>pending.set(id,r));};
const t=await send('Target.createTarget',{url:'about:blank'});
const at=await send('Target.attachToTarget',{targetId:t.result.targetId,flatten:true});
const sid=at.result.sessionId;
await send('Page.enable',{},sid); await send('Runtime.enable',{},sid);
const ev=async(e)=>{const r=await send('Runtime.evaluate',{expression:e,returnByValue:true},sid);return r.result&&r.result.result?r.result.result.value:null;};
const results=[];
for(const p of pages){
  for(const w of widths){
    await send('Emulation.setDeviceMetricsOverride',{width:w,height:900,deviceScaleFactor:1,mobile:w<700},sid);
    await send('Page.navigate',{url:base+p},sid);
    await new Promise(r=>setTimeout(r,600));
    const info=await ev(`(()=>{const de=document.documentElement;const over=[];document.querySelectorAll('*').forEach(el=>{const r=el.getBoundingClientRect();if(r.width>0&&r.right>de.clientWidth+1){over.push({tag:el.tagName,cls:(el.className||'').toString().slice(0,40),right:Math.round(r.right),w:Math.round(r.width)});}});return JSON.stringify({sw:de.scrollWidth,cw:de.clientWidth,over:over.slice(0,4),n:over.length});})()`);
    results.push({page:p,w,...JSON.parse(info||'{}')});
  }
}
chrome.kill(); server.close();
const bad=results.filter(r=>r.sw>r.cw+1);
console.log('combinations:',results.length,'| overflow:',bad.length);
for(const b of bad.slice(0,12)) console.log(`  ${b.page} @${b.w}px scrollW=${b.sw} clientW=${b.cw} offenders=${JSON.stringify(b.over)}`);
fs.writeFileSync('/tmp/responsive.json',JSON.stringify(results,null,1));
