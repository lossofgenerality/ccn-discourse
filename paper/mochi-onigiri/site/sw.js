// Offline cache for the Mochi and Onigiri report. Built 2026-12-05 14:10 UTC.
const CACHE='mo-paper-202612051410';
const FILES=["./", "diagrams.html", "img/apple-touch-icon.png", "img/ccn-brand-stacked.png", "img/ccn-brand-tile-512.png", "img/ccn-tile.svg", "img/chart-heldout-run2.svg", "img/chart-heldout-run3.svg", "img/chart-honesty.svg", "img/chart-time.svg", "img/fig-1-training.svg", "img/fig-2-lora.svg", "img/fig-3-reply.svg", "img/fig-4-arms.svg", "img/icon-192.png", "img/icon-32.png", "img/icon-512.png", "img/icon-maskable-512.png", "index.html", "manifest.webmanifest", "measurements.html", "mochi-onigiri-paper.pdf", "paper.html", "run-1.html", "run-2.html", "run-3.html"];
self.addEventListener('install',e=>{e.waitUntil(caches.open(CACHE).then(c=>c.addAll(FILES)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{if(e.request.method!=='GET')return;
 e.respondWith(caches.match(e.request).then(r=>r||fetch(e.request).then(res=>{
  if(res.ok&&(e.request.url.startsWith(self.location.origin)||e.request.url.includes('fonts.g'))){const cp=res.clone();caches.open(CACHE).then(c=>c.put(e.request,cp))}
  return res}).catch(()=>caches.match('./index.html'))))});
