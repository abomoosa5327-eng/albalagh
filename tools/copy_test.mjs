import { spawn } from 'node:child_process';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';

const ROOT = '/home/sandbox/albalagh/dist';
const CASES = process.argv[4] || '/tmp/copy_cases.json';
const OUT = process.argv[2] || '/tmp/copy_results.jsonl';
const LIMIT = +(process.argv[3] || 60);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.json': 'application/json', '.png': 'image/png', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.woff': 'font/woff', '.ttf': 'font/ttf' };
const server = http.createServer((req, res) => {
  const u = decodeURIComponent(req.url.split('?')[0]);
  let f = path.join(ROOT, u);
  if (u.endsWith('/')) f = path.join(f, 'index.html');
  fs.readFile(f, (err, buf) => {
    if (err) { res.writeHead(404); res.end('nf'); return; }
    res.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream' });
    res.end(buf);
  });
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const port = server.address().port;
const base = `http://127.0.0.1:${port}`;

const cases = JSON.parse(fs.readFileSync(CASES, 'utf8'));
const done = new Set();
if (fs.existsSync(OUT)) for (const line of fs.readFileSync(OUT, 'utf8').split('\n')) {
  if (!line.trim()) continue; try { done.add(JSON.parse(line).key); } catch (e) {}
}
const todo = cases.filter((c) => !done.has(c.key)).slice(0, LIMIT);
if (!todo.length) { console.log('ALL DONE'); server.close(); process.exit(0); }

const dport = 9500 + Math.floor(Math.random() * 400);
const chrome = spawn('google-chrome', ['--headless=new', `--remote-debugging-port=${dport}`, '--no-sandbox',
  '--disable-dev-shm-usage', '--disable-gpu', '--hide-scrollbars', 'about:blank'], { stdio: 'ignore' });
let wsUrl;
for (let i = 0; i < 120; i++) {
  try { const r = await fetch(`http://127.0.0.1:${dport}/json/version`); wsUrl = (await r.json()).webSocketDebuggerUrl; break; }
  catch (e) { await sleep(100); }
}
if (!wsUrl) { console.error('chrome did not start'); chrome.kill(); server.close(); process.exit(1); }
const ws = new WebSocket(wsUrl);
await new Promise((r) => ws.addEventListener('open', r));
let idc = 0; const pending = new Map();
ws.addEventListener('message', (ev) => {
  const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
});
const send = (method, params = {}, sessionId) => {
  const id = ++idc; const msg = { id, method, params }; if (sessionId) msg.sessionId = sessionId;
  ws.send(JSON.stringify(msg)); return new Promise((res) => pending.set(id, res));
};
const t = await send('Target.createTarget', { url: 'about:blank' });
const at = await send('Target.attachToTarget', { targetId: t.result.targetId, flatten: true });
const sid = at.result.sessionId;
await send('Page.enable', {}, sid); await send('Runtime.enable', {}, sid);
const ev = async (expr) => {
  const r = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true }, sid);
  return r.result && r.result.result ? r.result.result.value : null;
};
const out = fs.openSync(OUT, 'a');
for (const c of todo) {
  const rel = c.page.replace(ROOT, '');
  await send('Page.navigate', { url: `${base}${rel}?lang=${c.lang}` }, sid);
  await sleep(500);
  await ev(`(() => { window.__copied = null;
    try { navigator.clipboard.writeText = function (t) { window.__copied = t; return Promise.resolve(); }; } catch (e) {}
    try { if (window.Clipboard && Clipboard.prototype) Clipboard.prototype.writeText = function (t) { window.__copied = t; return Promise.resolve(); }; } catch (e) {}
    var sel = document.getElementById('copyLangSel2');
    if (sel) { sel.value = ${JSON.stringify(c.lang)}; sel.dispatchEvent(new Event('change', { bubbles: true })); }
    var b = document.querySelector('[data-act="copy"]');
    if (b) b.click();
    return true; })()`);
  await sleep(300);
  const got = await ev('window.__copied');
  fs.writeSync(out, JSON.stringify({ key: c.key, lang: c.lang, part: c.part, copied: got, expected: c.expected }) + '\n');
}
fs.closeSync(out);
chrome.kill(); server.close();
console.log('processed', todo.length);
