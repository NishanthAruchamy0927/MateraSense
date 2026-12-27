/* MaternaSense AI service worker. Generated into dist/sw.js at build time (see vite.config.ts).
 * Strategy:
 *  - Precache the complete app shell + every hashed build asset at install, so the app opens and
 *    navigates offline after one successful visit.
 *  - Navigations are answered from the cached index.html (SPA), refreshed in the background.
 *  - /api/ is NEVER cached here. Offline data lives in IndexedDB, managed by the app (see
 *    src/services/offlineCache.ts), so clinical API responses are not stored in the HTTP cache.
 */
const BUILD_ID = '__BUILD_ID__';
const CACHE_PREFIX = 'maternasense-shell-';
const CACHE = `${CACHE_PREFIX}${BUILD_ID}`;
const PRECACHE = __PRECACHE__;
const SUPPORTED_APP_ROUTES = ['/', '/dashboard', '/patients', '/labour-care-guide', '/alerts', '/tasks', '/handover', '/signals', '/ctg-research', '/settings'];

function isAppShellRoute(pathname) {
  if (SUPPORTED_APP_ROUTES.includes(pathname)) return true;
  return /^\/patients\/[A-Za-z0-9-]+(?:\/.*)?$/.test(pathname);
}

self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    try {
      const cache = await caches.open(CACHE);
      const critical = ['/', '/index.html', '/manifest.webmanifest'];
      for (const url of [...new Set([...critical, ...PRECACHE])]) {
        const response = await fetch(new Request(url, { cache: 'reload' }));
        if (!response.ok) {
          throw new Error(`Application-shell asset failed to precache: ${url} (${response.status})`);
        }
        await cache.put(url, response.clone());
      }
    } catch (error) {
      await caches.delete(CACHE);
      throw error;
    }
  })());
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    (async () => {
      const keys = await caches.keys();
      await Promise.all(keys.filter((k) => k.startsWith(CACHE_PREFIX) && k !== CACHE).map((k) => caches.delete(k)));
      await self.clients.claim();
    })()
  );
});

self.addEventListener('message', (event) => {
  if (event.data === 'SKIP_WAITING') self.skipWaiting();
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.startsWith('/api/') || url.pathname.startsWith('/docs') || url.pathname === '/openapi.json') return;

  if (req.mode === 'navigate') {
    event.respondWith(
      (async () => {
        if (!isAppShellRoute(url.pathname)) {
          try {
            return await fetch(req);
          } catch {
            return new Response('This route is not part of the cached MaternaSense application shell.', { status: 404, headers: { 'Content-Type': 'text/plain' } });
          }
        }
        const cache = await caches.open(CACHE);
        const shell = await cache.match('/index.html');
        // Refresh the shell in the background when online; serve the cached shell immediately.
        const refresh = fetch('/index.html', { cache: 'no-cache' })
          .then((r) => (r.ok ? cache.put('/index.html', r.clone()) : undefined))
          .catch(() => undefined);
        if (shell) {
          event.waitUntil(refresh);
          return shell;
        }
        try {
          return await fetch(req);
        } catch {
          return new Response('Offline and the app has not been cached yet. Open it once while online.', { status: 503, headers: { 'Content-Type': 'text/plain' } });
        }
      })()
    );
    return;
  }

  event.respondWith(
    (async () => {
      const cache = await caches.open(CACHE);
      const hit = await cache.match(req);
      if (hit) return hit;
      try {
        const res = await fetch(req);
        if (res.ok && res.type === 'basic') cache.put(req, res.clone());
        return res;
      } catch {
        return new Response('', { status: 504 });
      }
    })()
  );
});
