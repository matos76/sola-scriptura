/* Sola Scriptura — Service Worker Offline (App Shell + Capítulos Lidos + Manual) */
const CACHE_NAME = 'sola-scriptura-v3.1';
const SHELL_ASSETS = [
  '/',
  '/manifest.webmanifest',
  '/static/css/styles.css',
  '/static/js/app.js',
  '/static/js/atlas_data.js',
  '/static/js/manual_data.js',
  '/static/js/studio_features.js',
  '/static/assets/icon-sola.svg',
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(SHELL_ASSETS).catch(() => {}))
  );
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  // Nunca cacheia rotas privadas do curador ou autenticação
  if (url.pathname.startsWith('/api/curator') || url.pathname.startsWith('/api/auth')) {
    return;
  }

  // Network-first com fallback para cache offline (garante atualizações imediatas quando online e leitura offline no púlpito)
  event.respondWith(
    fetch(req)
      .then((res) => {
        if (res.ok) {
          const clone = res.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(req, clone));
        }
        return res;
      })
      .catch(() => caches.match(req))
  );
});
