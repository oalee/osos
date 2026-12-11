/* Workbench service worker: keeps the page shell so a reload during a server restart still draws (data comes from the page's own cache). */
const C = "workbench-shell-v1";
self.addEventListener("install", e => { e.waitUntil(caches.open(C).then(c => c.add("/")).then(() => self.skipWaiting())); });
self.addEventListener("activate", e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== C).map(k => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin || u.pathname.startsWith("/api/")) return;
  const shell = e.request.mode === "navigate" || u.pathname === "/" || u.pathname === "/index.html";
  if (!shell && !u.pathname.startsWith("/shots/")) return;
  const key = shell ? "/" : e.request;
  e.respondWith(fetch(e.request).then(r => { if (r.ok) { const cp = r.clone(); caches.open(C).then(c => c.put(key, cp)); } return r; }).catch(() => caches.match(key).then(r => r || Response.error())));
});
