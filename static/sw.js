
const CACHE_NAME = "digilife-v2";

const urlsToCache = [
  "/",
  "/static/home.css",
  "/static/manifest.json",
  "/static/icon-192.png"
];

// Install
self.addEventListener("install", event => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(async cache => {
      await Promise.all(
        urlsToCache.map(async url => {
          try {
            const response = await fetch(url);

            if (response.ok) {
              await cache.put(url, response);
            }
          } catch (error) {
            console.error("Failed to cache:", url, error);
          }
        })
      );

      return self.skipWaiting();
    })
  );
});

// Activate
self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys().then(keys =>
      Promise.all(
        keys
          .filter(key => key !== CACHE_NAME)
          .map(key => caches.delete(key))
      )
    ).then(() => self.clients.claim())
  );
});

// Fetch
self.addEventListener("fetch", event => {
  const request = event.request;
  const url = new URL(request.url);

  // Only handle requests from this origin
  if (url.origin !== self.location.origin) return;

  // Handle navigation requests
  if (request.mode === "navigate") {
    event.respondWith(
      fetch(request).catch(async () => {
        return await caches.match("/") ||
          Response.error();
      })
    );
    return;
  }

  // Handle other same-origin requests
  if (request.method !== "GET") return;

  event.respondWith(
    caches.match(request).then(cachedResponse => {
      return cachedResponse || fetch(request);
    })
  );
});
