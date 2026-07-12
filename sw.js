// Rust Companion service worker — offline app shell + runtime image cache.
const VERSION = 'rc-v12';
const SHELL = VERSION + '-shell';
const IMGS = VERSION + '-img';
const PRECACHE = [
  './',
  './index.html',
  './css/style.css',
  './js/app.js',
  './data/items.json',
  './data/raid.json',
  './data/recycle.json',
  './data/craft.json',
  './data/tech.json',
  './data/recipes.json',
  './data/wiki.json',
  './manifest.webmanifest',
  './icons/icon.svg',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/qr.png',
];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(SHELL).then(c => c.addAll(PRECACHE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys().then(keys => Promise.all(
      keys.filter(k => !k.startsWith(VERSION)).map(k => caches.delete(k))
    )).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return; // let cross-origin (rusthelp links) pass through

  // item icons: cache-first, stash in the image cache as browsed
  if (url.pathname.includes('/img/items/')) {
    e.respondWith(
      caches.match(req).then(hit => hit || fetch(req).then(res => {
        const copy = res.clone();
        caches.open(IMGS).then(c => c.put(req, copy));
        return res;
      }).catch(() => hit))
    );
    return;
  }

  // data JSON: network-first so patch updates land, fall back to cache offline
  if (url.pathname.endsWith('.json')) {
    e.respondWith(
      fetch(req).then(res => {
        const copy = res.clone();
        caches.open(SHELL).then(c => c.put(req, copy));
        return res;
      }).catch(() => caches.match(req))
    );
    return;
  }

  // shell: cache-first
  e.respondWith(caches.match(req).then(hit => hit || fetch(req)));
});
