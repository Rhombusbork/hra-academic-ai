const CACHE = 'hra-helper-v6';
const FILES = ['./', 'index.html', 'style.css', 'app.js', 'rules.js', 'data.js', 'real.js', 'tabs.js', 'make.html', 'make.js', 'py/build.py', 'py/defaults.json', 'data/20.json', 'manifest.webmanifest', 'icon.svg', 'icon-192.png', 'icon-512.png'];
self.addEventListener('install', (e) => e.waitUntil(caches.open(CACHE).then((c) => c.addAll(FILES))));
self.addEventListener('activate', (e) => e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k))))));
self.addEventListener('fetch', (e) => e.respondWith(fetch(e.request).catch(() => caches.match(e.request))));
