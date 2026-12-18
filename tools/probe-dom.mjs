import { spawn } from 'node:child_process';

const [,, url] = process.argv;
const port = 9800 + Math.floor(Math.random() * 150);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const chrome = spawn('google-chrome', ['--headless=new', `--remote-debugging-port=${port}`, '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', 'about:blank'], { stdio: 'ignore' });
let wsUrl;
for (let i = 0; i < 120; i++) {
  try { const r = await fetch(`http://127.0.0.1:${port}/json/version`); wsUrl = (await r.json()).webSocketDebuggerUrl; break; } catch (e) { await sleep(100); }
}
const ws = new WebSocket(wsUrl);
await new Promise((r) => ws.addEventListener('open', r));
let idc = 0; const pending = new Map();
ws.addEventListener('message', (ev) => { const m = JSON.parse(ev.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } });
const send = (method, params = {}, sessionId) => { const id = ++idc; const msg = { id, method, params }; if (sessionId) msg.sessionId = sessionId; ws.send(JSON.stringify(msg)); return new Promise((res) => pending.set(id, res)); };
const t = await send('Target.createTarget', { url: 'about:blank' });
const at = await send('Target.attachToTarget', { targetId: t.result.targetId, flatten: true });
const sid = at.result.sessionId;
await send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 2, mobile: true }, sid);
await send('Page.enable', {}, sid);
await send('Runtime.enable', {}, sid);
const nav = await send('Page.navigate', { url }, sid);
console.log('NAV:', JSON.stringify(nav.result));
await sleep(2500);
const expr = [
  'location.href',
  'document.readyState',
  'document.body ? document.body.children.length : -1',
  "document.querySelectorAll('[data-act]').length",
  "document.querySelectorAll('button').length",
  "!!document.getElementById('designSheet')"
].join(' + " | " + ');
const r = await send('Runtime.evaluate', { expression: expr, returnByValue: true }, sid);
console.log('PROBE:', JSON.stringify(r.result).slice(0, 400));
chrome.kill(); process.exit(0);
