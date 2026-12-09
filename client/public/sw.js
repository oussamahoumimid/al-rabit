// Minimal service worker: makes the game installable and lets the page shell
// open even on a flaky connection. Always tries the network first, so a new
// deploy is picked up immediately; the cache is only a fallback.
const CACHE = "al-rabit-v1";

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => event.waitUntil(self.clients.claim()));

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  // Never touch realtime traffic, other sites, or non-GET requests.
  if (event.request.method !== "GET" || url.origin !== location.origin || url.pathname.startsWith("/socket.io")) return;
  event.respondWith(
    fetch(event.request)
      .then((res) => {
        if (res.ok) {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(event.request, copy));
        }
        return res;
      })
      .catch(() => caches.match(event.request).then((hit) => hit || caches.match("/"))),
  );
});
