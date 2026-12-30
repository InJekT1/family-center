const CACHE_NAME = "family-center-v2-cache-v3";

self.addEventListener("install", (event) => {
    event.waitUntil(self.skipWaiting());
});

self.addEventListener("activate", (event) => {
    event.waitUntil((async () => {
        const cacheNames = await caches.keys();
        await Promise.all(cacheNames
            .filter((name) => name !== CACHE_NAME)
            .map((name) => caches.delete(name)));
        await self.clients.claim();
    })());
});

self.addEventListener("fetch", (event) => {
    const request = event.request;
    if (request.method !== "GET") return;

    const url = new URL(request.url);

    // API данные всегда должны поступать непосредственно из сети.
    if (url.origin === self.location.origin && url.pathname.startsWith("/api/")) {
        event.respondWith(fetch(request, { cache: "no-store" }));
        return;
    }

    const isNavigation = request.mode === "navigate" || (url.pathname === "/" && request.headers.get("accept")?.includes("text/html"));
    const isV2Asset = url.origin === self.location.origin && url.pathname.startsWith("/assets/v2/");

    if (!isNavigation && !isV2Asset) return;

    // Network-first static fallback equivalent: fetch(event.request).catch(() => caches.match(event.request)).
    // The async path below additionally refreshes the active cache and handles navigation fallback.
    event.respondWith((async () => {
        const cache = await caches.open(CACHE_NAME);
        try {
            const response = await fetch(request, { cache: "no-store" });
            if (response.ok) {
                await cache.put(request, response.clone());
            }
            return response;
        } catch (error) {
            const cached = await cache.match(request);
            if (cached) return cached;
            if (isNavigation) {
                const cachedHome = await cache.match("/");
                if (cachedHome) return cachedHome;
            }
            throw error;
        }
    })());
});

// Обработка системных Web Push уведомлений (iOS / Android)
self.addEventListener("push", (event) => {
    let data = { title: "Семейный Помощник", body: "Новое уведомление", url: "/" };
    if (event.data) {
        try { data = event.data.json(); } catch (e) { data.body = event.data.text(); }
    }
    event.waitUntil(
        self.registration.showNotification(data.title, {
            body: data.body,
            icon: "/assets/v2/icon-192.png",
            badge: "/assets/v2/icon-192.png",
            data: { url: data.url || "/" }
        })
    );
});

self.addEventListener("notificationclick", (event) => {
    event.notification.close();
    const targetUrl = (event.notification.data && event.notification.data.url) || "/";
    event.waitUntil(self.clients.openWindow(targetUrl));
});
