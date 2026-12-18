import { spawn } from 'node:child_process';
import fs from 'node:fs';

const [,, url, out, wStr, hStr, scrollStr, clickSel] = process.argv;
const w = +wStr || 390, h = +hStr || 844, scrollTo = +scrollStr || 0;
const port = 9200 + Math.floor(Math.random() * 300);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const chrome = spawn('google-chrome', ['--headless=new', `--remote-debugging-port=${port}`, '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--hide-scrollbars', 'about:blank'], { stdio: 'ignore' });
let wsUrl;
for (let i = 0; i < 120; i++) {
  try { const r = await fetch(`http://127.0.0.1:${port}/json/version`); wsUrl = (await r.json()).webSocketDebuggerUrl; break; } catch (e) { await sleep(100); }
}
if (!wsUrl) { console.error('chrome did not start'); process.exit(1); }
const ws = new WebSocket(wsUrl);
await new Promise((r) => ws.addEventListener('open', r));
let idc = 0; const pending = new Map();
ws.addEventListener('message', (ev) => { const m = JSON.parse(ev.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } });
const send = (method, params = {}, sessionId) => { const id = ++idc; const msg = { id, method, params }; if (sessionId) msg.sessionId = sessionId; ws.send(JSON.stringify(msg)); return new Promise((res) => pending.set(id, res)); };

const t = await send('Target.createTarget', { url: 'about:blank' });
const at = await send('Target.attachToTarget', { targetId: t.result.targetId, flatten: true });
const sid = at.result.sessionId;
await send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 2, mobile: w < 700 }, sid);
await send('Page.enable', {}, sid);
await send('Runtime.enable', {}, sid);
await send('Page.navigate', { url }, sid);
await sleep(2200);

const ev = async (expr) => {
  const r = await send('Runtime.evaluate', { expression: expr, returnByValue: true }, sid);
  return r.result && r.result.result ? r.result.result.value : null;
};

await ev("(function(){var b=document.querySelector('[data-act=design]');if(b)b.scrollIntoView({block:'center'});return 1})()");
await sleep(300);
const rect = await ev("(function(){var b=document.querySelector('[data-act=design]');if(!b)return null;var r=b.getBoundingClientRect();return JSON.stringify({x:Math.round(r.x+r.width/2),y:Math.round(r.y+r.height/2)})})()");
if (!rect) { console.log('NO_BUTTON'); process.exit(1); }
const p = JSON.parse(rect);
for (const type of ['mousePressed', 'mouseReleased']) {
  await send('Input.dispatchMouseEvent', { type, x: p.x, y: p.y, button: 'left', clickCount: 1 }, sid);
}
await sleep(1200);

if (clickSel) {
  const hit = await ev("(function(){var b=document.querySelector(" + JSON.stringify(clickSel) + ");if(!b)return 'none';b.click();return b.getAttribute('data-title-font')||b.textContent.trim()})()");
  console.log('CLICKED:', hit);
  await sleep(1200);
}

const scrolled = await ev("(function(){var box=document.querySelector('#designSheet .sheet-box');if(!box)return 'no-box';box.scrollTop=" + scrollTo + ";return box.scrollTop})()");
await sleep(500);
const state = await ev("(function(){var s=document.getElementById('designSheet');return JSON.stringify({open:!!(s&&s.classList.contains('on')),scroll:" + scrolled + ",pills:document.querySelectorAll('#designSheet [data-title-font]').length,sw:document.querySelectorAll('#designSheet [data-theme]').length,frames:document.querySelectorAll('#designSheet [data-frame]').length})})()");
console.log('STATE:', state);

const shot = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false }, sid);
fs.writeFileSync(out, Buffer.from(shot.result.data, 'base64'));
console.log('saved', out);
chrome.kill();
process.exit(0);
