const CACHE = 'albalagh-v3';
const PRECACHE = ["/","/styles.css","/i18n.js","/app.js","/manifest.webmanifest","/assets/icon.svg","/search-index.json","/fonts/Lalezar-400-ar.woff2","/fonts/Lalezar-400-latin.woff2","/fonts/SalahSymbol-ar.woff2","/fonts/Tajawal-400-ar.woff2","/fonts/Tajawal-400-latin.woff2","/fonts/Tajawal-500-ar.woff2","/fonts/Tajawal-500-latin.woff2","/fonts/Tajawal-700-ar.woff2","/fonts/Tajawal-700-latin.woff2","/fonts/Tajawal-800-ar.woff2","/fonts/Tajawal-800-latin.woff2","/book/islam-din-rusul-allah","/book/islam-din-rusul-allah/1","/book/islam-din-rusul-allah/2","/book/islam-din-rusul-allah/3","/book/islam-din-rusul-allah/4","/book/islam-din-rusul-allah/5","/book/islam-din-rusul-allah/6","/book/islam-din-rusul-allah/7","/book/islam-din-rusul-allah/8","/book/khalq-wa-ghaya","/book/khalq-wa-ghaya/1","/book/khalq-wa-ghaya/2","/book/khalq-wa-ghaya/3","/book/khalq-wa-ghaya/4","/book/khalq-wa-ghaya/5","/book/khalq-wa-ghaya/6","/book/khalq-wa-ghaya/7","/book/khalq-wa-ghaya/8","/book/khalq-wa-ghaya/9","/book/khalq-wa-ghaya/10","/book/khalq-wa-ghaya/11","/book/khalq-wa-ghaya/12","/book/khalq-wa-ghaya/13","/book/khalq-wa-ghaya/14","/book/khalq-wa-ghaya/15","/book/risala-wahida","/book/risala-wahida/1","/book/risala-wahida/2","/book/risala-wahida/3","/book/risala-wahida/4","/book/risala-wahida/5","/book/risala-wahida/6","/book/risala-wahida/7","/book/islam-brief","/book/islam-brief/1","/book/islam-brief/2","/book/islam-brief/3","/book/islam-brief/4","/book/islam-brief/5","/book/din-alislam","/book/din-alislam/1","/book/din-alislam/2","/book/din-alislam/3","/book/din-alislam/4","/book/din-alislam/5","/book/din-alislam/6","/book/din-alislam/7","/book/din-alislam/8","/book/din-alislam/9","/book/din-alislam/10"];
self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => Promise.all(PRECACHE.map((u) => c.add(new Request(u, { cache: 'reload' })).catch(() => null)))).then(() => self.skipWaiting()));
});
self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  e.respondWith(
    caches.match(req).then((hit) => hit || fetch(req).then((res) => {
      const copy = res.clone();
      caches.open(CACHE).then((c) => c.put(req, copy)).catch(() => {});
      return res;
    }).catch(() => caches.match('/')))
  );
});