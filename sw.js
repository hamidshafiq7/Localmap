// Keeps the site usable offline after the first visit (network first).
const CACHE = 'wah-maps-v1';
self.addEventListener('install', e =>
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './index.html']))));
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith(fetch(e.request).then(res => {
    if (res.ok) {
      const copy = res.clone();
      caches.open(CACHE).then(c => c.put(e.request, copy));
    }
    return res;
  }).catch(() => caches.match(e.request, { ignoreSearch: true })));
});
