const CACHE_NAME = "family-center-v2-app-shell-v4";
const APP_SHELL = ["/"];

self.addEventListener("install", event => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE_NAME);
    await Promise.all(APP_SHELL.map(async path => {
      try {
        const response = await fetch(path, { cache: "no-store" });
        if (response.ok) await cache.put(path, response);
      } catch (_) {}
    }));
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", event => {
  event.waitUntil((async () => {
    const names = await caches.keys();
    await Promise.all(names.filter(name => name !== CACHE_NAME && name.startsWith("family-center-v2-"))
      .map(name => caches.delete(name)));
    await self.clients.claim();
  })());
});

self.addEventListener("fetch", event => {
  const request = event.request;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  // Authenticated API responses must never be persisted by the service worker.
  if (url.pathname.startsWith("/api/")) {
    event.respondWith(fetch(request, { cache: "no-store" }));
    return;
  }

  const isNavigation = request.mode === "navigate"
    || (url.pathname === "/" && request.headers.get("accept")?.includes("text/html"));
  const isAsset = url.pathname.startsWith("/assets/v2/");
  const isManifest = url.pathname === "/manifest.json";
  if (!isNavigation && !isAsset && !isManifest) return;

  event.respondWith((async () => {
    const cache = await caches.open(CACHE_NAME);
    const cached = await cache.match(request, { ignoreVary: isNavigation });
    const update = fetch(request, { cache: "no-store" }).then(response => {
      if (response.ok && (isNavigation || isAsset || isManifest)) {
        const safeResponse = response.clone();
        return cache.put(request, safeResponse).then(() => response);
      }
      return response;
    });
    if (cached) {
      // Return the local shell/asset immediately and refresh its cache in parallel.
      event.waitUntil(update.then(() => undefined).catch(() => undefined));
      return cached;
    }
    try {
      return await update;
    } catch (error) {
      if (isNavigation) {
        const home = await cache.match("/");
        if (home) return home;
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
