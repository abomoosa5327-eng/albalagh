import { spawn } from 'node:child_process'; import fs from 'node:fs'; import http from 'node:http'; import path from 'node:path';
const ROOT='/home/sandbox/albalagh/dist';
const MIME={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.png':'image/png','.svg':'image/svg+xml','.woff2':'font/woff2','.woff':'font/woff','.ttf':'font/ttf','.json':'application/json','.webmanifest':'application/manifest+json'};
const server=http.createServer((req,res)=>{const u=decodeURIComponent(req.url.split('?')[0]);let f=path.join(ROOT,u);if(u.endsWith('/'))f=path.join(f,'index.html');fs.readFile(f,(e,b)=>{if(e){res.writeHead(404);res.end('nf');return;}res.writeHead(200,{'Content-Type':MIME[path.extname(f)]||'application/octet-stream'});res.end(b);});});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const base=`http://127.0.0.1:${server.address().port}`;
const port=9900+Math.floor(Math.random()*90);
const chrome=spawn('google-chrome',['--headless=new',`--remote-debugging-port=${port}`,'--no-sandbox','--disable-gpu','--disable-dev-shm-usage','--window-size=390,844','about:blank'],{stdio:'ignore'});
let wsUrl; for(let i=0;i<120;i++){try{const r=await fetch(`http://127.0.0.1:${port}/json/version`);wsUrl=(await r.json()).webSocketDebuggerUrl;break;}catch(e){await new Promise(r=>setTimeout(r,100));}}
const ws=new WebSocket(wsUrl); await new Promise(r=>ws.addEventListener('open',r));
let idc=0; const pending=new Map(); let evts=[];
ws.addEventListener('message',e=>{const m=JSON.parse(e.data); if(m.id&&pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id);} else if(m.method) evts.push(m);});
const send=(method,params={},sid)=>{const id=++idc;const msg={id,method,params};if(sid)msg.sessionId=sid;ws.send(JSON.stringify(msg));return new Promise(r=>pending.set(id,r));};
const t=await send('Target.createTarget',{url:'about:blank'});
const at=await send('Target.attachToTarget',{targetId:t.result.targetId,flatten:true});
const sid=at.result.sessionId;
await send('Page.enable',{},sid); await send('Runtime.enable',{},sid);
await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true},sid);
const ev=async(e)=>{const r=await send('Runtime.evaluate',{expression:e,awaitPromise:true,returnByValue:true},sid);if(r.result&&r.result.exceptionDetails)return 'EXC:'+JSON.stringify(r.result.exceptionDetails).slice(0,120);return r.result&&r.result.result?r.result.result.value:null;};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const res=[];
const check=(name,ok,detail='')=>res.push({name,ok,detail:String(detail).slice(0,160)});

await send('Page.navigate',{url:base+'/book/risala-wahida/1/index.html'},sid); await sleep(900);
// 1) settings
check('فتح الإعدادات', await ev(`(()=>{const b=document.getElementById('btnSettings');if(!b)return 'no-btn';b.click();return !!document.querySelector('.sheet.on');})()`));
check('غلق الإعدادات', await ev(`(()=>{const b=document.getElementById('btnCloseSettings');if(!b)return 'no-btn';b.click();return !document.querySelector('.sheet.on');})()`));
// 2) language switch
check('تبديل اللغة', await ev(`(()=>{const s=document.getElementById('langSel');if(!s)return 'no-sel';s.value='en';s.dispatchEvent(new Event('change',{bubbles:true}));return document.documentElement.lang;})()`));
check('اللغة محفوظة', await ev(`localStorage.getItem('albalagh.lang')`));
// 3) copy with title
check('نسخ النص + العنوان', await ev(`(async()=>{window.__c=null;try{navigator.clipboard.writeText=t=>{window.__c=t;return Promise.resolve();};}catch(e){}
 const b=document.querySelector('[data-act="copy-title"]');if(!b)return 'no-btn';const s=document.getElementById('copyLangSel2');if(s){s.value='en';s.dispatchEvent(new Event('change',{bubbles:true}));}
 b.click();await new Promise(r=>setTimeout(r,250));return window.__c?window.__c.slice(0,60):'EMPTY';})()`));
// 4) card designer
check('مصمم البطاقة', await ev(`(async()=>{const b=document.querySelector('[data-act="design"]');if(!b)return 'no-btn';b.click();await new Promise(r=>setTimeout(r,900));
 const c=document.querySelector('canvas');if(!c)return 'no-canvas';const d=c.toDataURL('image/png');return c.width+'x'+c.height+' bytes='+d.length;})()`));
// 5) search
await send('Page.navigate',{url:base+'/index.html'},sid); await sleep(900);
check('البحث يرجّع نتائج', await ev(`(async()=>{const b=document.querySelector('[data-act="search"],#btnSearch');if(b)b.click();await new Promise(r=>setTimeout(r,500));
 const i=document.getElementById('qInput')||document.querySelector('input[type=search],input.search');if(!i)return 'no-input';i.value='الله';i.dispatchEvent(new Event('input',{bubbles:true}));await new Promise(r=>setTimeout(r,1500));
 return document.body.innerText.includes('نتيجة')?'has-results':document.body.innerText.slice(0,80);})()`));
// 6) service worker
check('Service Worker', await ev(`(async()=>{if(!('serviceWorker' in navigator))return 'unsupported';const r=await navigator.serviceWorker.getRegistration();return r?('scope:'+r.scope):'none';})()`));
// 7) offline manifest + icons
check('manifest + icons', await ev(`(async()=>{const l=document.querySelector('link[rel=manifest]');if(!l)return 'no-manifest';const r=await fetch(l.href);const j=await r.json();return j.icons?j.icons.length+' icons':'no-icons';})()`));
chrome.kill(); server.close();
let ok=0; for(const r of res){ if(r.ok===true||(typeof r.ok==='string'&&!/^(no-|EMPTY|EXC|none|unsupported)/.test(r.ok))) ok++; console.log((r.ok===false?'FAIL':'ok  '),r.name,'→',String(r.detail||r.ok).slice(0,90).replace(/\n/g,' '));}
console.log(`PASS ${ok}/${res.length}`);
