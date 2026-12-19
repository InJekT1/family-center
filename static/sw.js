const CACHE_VERSION = 'family-center-shell-v108';
const REQUIRED_OFFLINE_ASSETS = [
    '/static/family-center-inline.css?v=5',
    '/static/family-center-ui.css?v=34',
    '/static/offline.html',
    '/static/local-security.js?v=2',
    '/static/secure-offline-store.js?v=8',
    '/static/secure-offline-session.js?v=13',
    '/static/secure-offline-bridge.js?v=2',
    '/static/offline-tasks.js?v=50'
];
const SHELL_ASSETS = [
    '/static/family-center-inline.css?v=5',
    '/static/family-center-ui.css?v=34',
    '/static/family-center-ui.js?v=17',
    '/static/car-calculators.js?v=2',
    '/static/manifest.json',
    '/static/icon-192.png',
    '/static/icon-512.png',
    '/static/apple-touch-icon.png',
    '/static/offline.html',
    '/static/local-security.js?v=2',
    '/static/secure-offline-store.js?v=8',
    '/static/secure-offline-session.js?v=13',
    '/static/offline-tasks.js?v=50',
    '/static/secure-offline-bridge.js?v=2'
];

self.addEventListener('install', (event) => {
    event.waitUntil((async () => {
        const cache = await caches.open(CACHE_VERSION);
        // Do not activate a worker that cannot render the essential offline screen.
        // Optional icons and enhancements remain best-effort to avoid blocking installation.
        await cache.addAll(REQUIRED_OFFLINE_ASSETS);
        const required = new Set(REQUIRED_OFFLINE_ASSETS);
        await Promise.all(SHELL_ASSETS.filter(url => !required.has(url)).map(async (url) => {
            try { await cache.add(url); } catch (error) { console.warn('[Family Center] Could not precache optional shell asset:', url); }
        }));
        await self.skipWaiting();
    })());
});

self.addEventListener('activate', (event) => {
    event.waitUntil((async () => {
        const names = await caches.keys();
        await Promise.all(names.filter(name => name.startsWith('family-center-') && name !== CACHE_VERSION).map(name => caches.delete(name)));
        await self.clients.claim();
    })());
});

self.addEventListener('fetch', (event) => {
    const request = event.request;
    if (request.method !== 'GET') return;
    const url = new URL(request.url);
    if (url.origin !== self.location.origin) return;
    // Private pages and API responses may contain health and financial data; do not cache them.
    if (url.pathname.startsWith('/api/') || url.pathname === '/sw.js') return;
    if (url.pathname.startsWith('/static/')) {
        event.respondWith((async () => {
            const cache = await caches.open(CACHE_VERSION);
            // The offline document is the security/access gate for locally cached family data.
            // Refresh it from the network whenever possible so a newly added gate is not hidden
            // behind an older cached shell; retain the last good copy for genuine offline launches.
            if (url.pathname === '/static/offline.html') {
                try {
                    const response = await fetch(request);
                    if (response && response.ok) await cache.put(request, response.clone());
                    if (response) return response;
                } catch (_) { /* Fall back to the last successfully cached offline shell. */ }
                return await cache.match(request) || new Response('Офлайн-страница недоступна.', {
                    status: 503, headers: { 'Content-Type': 'text/plain; charset=utf-8' }
                });
            }
            const cached = await cache.match(request);
            const network = fetch(request).then(response => { if (response && response.ok) cache.put(request, response.clone()); return response; }).catch(() => null);
            return cached || await network || new Response('Ресурс недоступен без интернета.', { status: 503, headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
        })());
        return;
    }
    if (request.mode === 'navigate') {
        event.respondWith((async () => {
            try { return await fetch(request); }
            catch (error) {
                const cache = await caches.open(CACHE_VERSION);
                return await cache.match('/static/offline.html') || new Response(
                    '<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Нет подключения</title><body><h1>Нет подключения</h1><p>Откройте приложение ещё раз после восстановления интернета.</p></body></html>',
                    { status: 503, headers: { 'Content-Type': 'text/html; charset=utf-8' } }
                );
            }
        })());
    }
});

self.addEventListener('push', (event) => {
    let data = { title: 'Семейный Центр', body: 'Новое уведомление', url: '/', tag: '' };
    if (event.data) {
        try {
            const incoming = event.data.json();
            if (incoming && typeof incoming === 'object') data = { ...data, ...incoming };
        } catch (error) {
            data.body = event.data.text();
        }
    }
    let safeUrl = '/';
    try {
        const parsed = new URL(typeof data.url === 'string' ? data.url : '/', self.location.origin);
        if (parsed.origin === self.location.origin) safeUrl = parsed.pathname + parsed.search + parsed.hash;
    } catch (error) {
        // Keep the safe app-home fallback.
    }
    const title = String(data.title || 'Семейный Центр').slice(0, 180);
    const body = String(data.body || 'Новое уведомление').slice(0, 500);
    const tag = typeof data.tag === 'string' ? data.tag.slice(0, 180) : '';
    event.waitUntil(self.registration.showNotification(title, {
        body, icon: '/static/icon-192.png', badge: '/static/icon-192.png',
        tag, renotify: false, data: { url: safeUrl }
    }));
});

self.addEventListener('notificationclick', (event) => {
    event.notification.close();
    let targetUrl = self.location.origin + '/';
    try {
        const requestedUrl = new URL((event.notification.data && event.notification.data.url) || '/', self.location.origin);
        // Notifications may only navigate within this app, never to an arbitrary external origin.
        if (requestedUrl.origin === self.location.origin) targetUrl = requestedUrl.href;
    } catch (error) {
        // Keep the safe app-home fallback for malformed notification URLs.
    }
    event.waitUntil((async () => {
        const windows = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
        for (const client of windows) {
            if (client.url.startsWith(self.location.origin) && 'focus' in client) { await client.navigate(targetUrl); return client.focus(); }
        }
        return self.clients.openWindow(targetUrl);
    })());
});
