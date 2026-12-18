// قياس الوميض: layout-shift + تغيّر أبعاد أول شاشة مع الوقت (كاش مقفول، شبكة بطيئة شوية)
import { spawn } from 'node:child_process';

const [,, url, waitMsArg] = process.argv;
const waitMs = +waitMsArg || 3000;
const port = 9600 + Math.floor(Math.random() * 300);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const chrome = spawn('google-chrome', [
  '--headless=new', `--remote-debugging-port=${port}`, '--no-sandbox', '--disable-dev-shm-usage',
  '--disable-gpu', '--hide-scrollbars', 'about:blank'
], { stdio: 'ignore' });

let wsUrl;
for (let i = 0; i < 120; i++) {
  try { const r = await fetch(`http://127.0.0.1:${port}/json/version`); wsUrl = (await r.json()).webSocketDebuggerUrl; break; }
  catch (e) { await sleep(100); }
}
if (!wsUrl) { console.error('chrome did not start'); chrome.kill(); process.exit(1); }

const ws = new WebSocket(wsUrl);
await new Promise((r) => ws.addEventListener('open', r));
let idc = 0; const pending = new Map();
ws.addEventListener('message', (ev) => {
  const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
});
function send(method, params = {}, sessionId) {
  const id = ++idc;
  const msg = { id, method, params };
  if (sessionId) msg.sessionId = sessionId;
  ws.send(JSON.stringify(msg));
  return new Promise((res) => pending.set(id, res));
}

const t = await send('Target.createTarget', { url: 'about:blank' });
const targetId = t.result.targetId;
const at = await send('Target.attachToTarget', { targetId, flatten: true });
const sid = at.result.sessionId;

await send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 2, mobile: true }, sid);
await send('Network.enable', {}, sid);
await send('Network.setCacheDisabled', { cacheDisabled: true }, sid);
await send('Network.emulateNetworkConditions', {
  offline: false, latency: 120, downloadThroughput: 700 * 1024 / 8, uploadThroughput: 200 * 1024 / 8
}, sid);
await send('Page.enable', {}, sid);
await send('Runtime.enable', {}, sid);

const probe = `(() => {
  window.__m = { shifts: [], boxes: [], fonts: [] };
  try {
    new PerformanceObserver((l) => {
      l.getEntries().forEach((e) => { if (!e.hadRecentInput) window.__m.shifts.push(+e.value.toFixed(5)); });
    }).observe({ type: 'layout-shift', buffered: true });
  } catch (e) {}
  function box(sel) {
    var el = document.querySelector(sel);
    if (!el) return null;
    var r = el.getBoundingClientRect();
    return sel + ':' + Math.round(r.width) + 'x' + Math.round(r.height) + '@' + Math.round(r.top);
  }
  var sels = ['.brand b', 'h1', '.body', '.langsel'];
  function sample() {
    var booting = document.documentElement.classList.contains('booting');
    window.__m.boxes.push((booting ? 'HIDDEN ' : 'SHOWN ') + sels.map(box).join(' | '));
    if (window.__m.fonts.length < 40) window.__m.fonts.push(document.fonts ? document.fonts.status : 'n/a');
  }
  setTimeout(sample, 0);
  var iv = setInterval(sample, 100);
  setTimeout(function () { clearInterval(iv); }, 3000);
  return 'ok';
})()`;
await send('Page.addScriptToEvaluateOnNewDocument', { source: probe }, sid);
await send('Page.navigate', { url }, sid);
await sleep(waitMs);
const r = await send('Runtime.evaluate', {
  expression: `JSON.stringify({
    shifts: window.__m ? window.__m.shifts : null,
    distinctBoxes: window.__m ? Array.from(new Set(window.__m.boxes)) : null,
    frames: window.__m ? window.__m.boxes.length : 0,
    fonts: window.__m ? Array.from(new Set(window.__m.fonts)) : null,
    fontStatus: document.fonts ? document.fonts.status : 'n/a',
    cls: window.__m ? window.__m.shifts.reduce((a, b) => a + b, 0) : null
  })`, returnByValue: true
}, sid);
console.log(r.result.result.value);
chrome.kill(); ws.close();
process.exit(0);
